"""Local development dashboard for trusted game folders. Python 3.9+."""
import argparse
import json
import mimetypes
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

HOME = Path(__file__).resolve().parent
PREFS = Path.home() / '.game-dev-dashboard' / 'projects.json'
KEY = '/' + secrets.token_urlsafe(24) + '/'
LOCK = threading.RLock()
PROJECTS = {}
CURRENT = ''
NOTICE = ''
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')
EXPORTS = {'nx': 'dependencies.html', 'beads': 'beads-tasks.html'}


def now():
    return int(time.time() * 1000)


def addr(server):
    return '127.0.0.1:' + str(server.server_port)


def command(root, args, timeout=30, beads=False):
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(('GIT_DIR', 'GIT_COMMON_DIR', 'GIT_INDEX_FILE',
                                        'GIT_WORK_TREE', 'BEADS_', 'BD_DB', 'BD_DIR'))}
    env.update(PYTHONIOENCODING='utf-8', PYTHONUTF8='1', NO_COLOR='1')
    if beads:
        env['BEADS_NO_DAEMON'] = '1'
        env['BEADS_NO_TELEMETRY'] = '1'
        env['BD_NO_TELEMETRY'] = '1'
        env['PATH'] = os.pathsep.join([str(Path(args[0]).parent), env.get('PATH', '')])
    try:
        proc = subprocess.run(args, cwd=root, stdin=subprocess.DEVNULL, capture_output=True,
                              encoding='utf-8', errors='replace', shell=False, timeout=timeout,
                              env=env, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except subprocess.TimeoutExpired:
        raise RuntimeError('Command timed out. Try Refresh when the project is available.')
    if proc.returncode:
        msg = (proc.stderr.strip() or proc.stdout.strip() or 'Exit code ' + str(proc.returncode))
        raise RuntimeError(ANSI.sub('', msg)[-1200:])
    return proc.stdout.lstrip('\ufeff'), proc.stderr


def flow(root, verb):
    out, err = command(root, [sys.executable, 'tools/flow.py', verb],
                       timeout=600 if verb == 'graph' else 90)
    return ANSI.sub('', (out + '\n' + err).strip())[-500000:]


def find_beads(root):
    # Only inspect known tooling locations. Don't traverse the game or build caches.
    name = 'bd.exe' if os.name == 'nt' else 'bd'
    dirs = ['.studio/bin', '.studio/tools', '.studio/tools/bin', '.studio/beads',
            '.studio/flow/bin', '.studio/flow/tools', '.studio/flow', '.studio', 'tools/bin',
            'tools/beads', 'tools', '.tools/bin', '.tools', '.beads/bin', 'bin', '']
    for folder in dirs:
        f = root / folder / name
        if f.is_file():
            return str(f)
    for d in ('.studio/bin', '.studio/tools', '.studio/vendor', '.studio/beads',
              '.studio/deps', '.studio/flow/tools', '.studio/flow/bin', '.studio/bd',
              '.studio/toolchain', '.studio/third_party', 'tools/bin', 'tools/vendor', '.tools'):
        for depth in (0, 1, 2, 3):
            f = next((x for x in (root / d).glob('*/' * depth + name) if x.is_file()), None)
            if f:
                return str(f)
    for d in (Path.home()/'.local/bin', Path.home()/'go/bin', Path.home()/'.beads/bin'):
        if (d/name).is_file():
            return str(d/name)
    return shutil.which(name)


def bd_rows(root, binary, args):
    out, _ = command(root, [binary, '--readonly', *args, '--limit', '0', '--json'], beads=True)
    try:
        value = json.loads(out)
    except ValueError:
        raise RuntimeError('Beads did not return a JSON task list.')
    if isinstance(value, dict) and 'data' in value:
        value = value['data']
    if isinstance(value, dict):
        value = value.get('issues', value.get('items', value))
    if value is None:
        value = []
    if not isinstance(value, list) or any(not isinstance(t, dict) or not t.get('id') for t in value):
        raise RuntimeError('Unexpected Beads list format. No history was replaced.')
    return value


def issues(root, binary):
    records = bd_rows(root, binary, ['list', '--all'])
    # One task per ID. A reopened issue must no longer count as closed.
    result = {}
    for row in records:
        if not row.get('status'):
            raise RuntimeError('A task is missing its status. Cannot calculate progress.')
        result[row['id']] = dict(id=str(row['id']), title=str(row.get('title') or row['id']),
                                 status=str(row['status']).lower(),
                                 date=row.get('closed_at') or '',
                                 reason=str(row.get('close_reason') or '')[:900],
                                 worker=str(row.get('assignee') or ''),
                                 priority=row.get('priority'))
    return list(result.values())


def queue_text(rows, ready):
    buckets = {k: [] for k in ('Active', 'Ready', 'Blocked', 'Open')}
    for r in rows:
        status = r['status']
        if status in ('closed', 'deferred', 'tombstone'):
            continue
        key = ('Active' if status in ('in_progress','hooked') else 'Ready' if r['id'] in ready
               else 'Blocked' if status == 'blocked' else 'Open')
        title = ' '.join(r['title'].split())
        pr = '' if r['priority'] is None else 'P' + str(r['priority']) + ' '
        buckets[key].append('  ' + r['id'] + ' ' + pr + title)
    return '\n'.join(f'{k} ({len(v)})\n' + '\n'.join(v) for k, v in buckets.items())


def git_history(root):
    git = shutil.which('git.exe' if os.name == 'nt' else 'git')
    if not git:
        if os.name == 'nt':
            for env in ('ProgramFiles', 'LOCALAPPDATA'):
                f = Path(os.getenv(env, 'C:/')) / ('Git/cmd/git.exe' if env == 'ProgramFiles' else 'Programs/Git/cmd/git.exe')
                if f.is_file():
                    git = str(f)
                    break
        if not git:
            raise RuntimeError('Git is unavailable on PATH.')
    try:
        log, _ = command(root, [git, '--no-pager', '--no-optional-locks', 'log', '-250',
                                '--no-show-signature', '--no-notes', '--format=%H%x00%cI%x00%an%x00%s'])
    except RuntimeError as exc:
        if 'does not have any commits' in str(exc):
            return []
        raise
    result = []
    for line in log.split('\n'):
        parts = line.split('\0', 3)
        if len(parts) == 4:
            sha, date, author, title = parts
            result.append(dict(id=sha, title=title, date=date, status='commit', worker=author))
    return result


def validations(raw):
    matches = re.findall(r'^\s*([\w.]+-[\w.-]+)\s+Validated locally\s+([0-9a-f]{7,64})\b', raw, re.M | re.I)
    return [dict(id=k, title='Validated locally', date='', status='validation', reason=v)
            for k, v in matches]


class Project:
    def __init__(self, root, binary=''):
        self.root = root
        self.id = secrets.token_hex(10)
        self.binary = binary
        self.flow_dir = root / '.studio' / 'flow'
        self.graph_server = None
        self.job = ''
        self.attempt = 0
        self.last_history = 0
        self.state = dict(raw='', error='', checked=0, graphMessage='', graphOK=None,
                          stamp=0, history=[], source='', historyAt=0, historyError='',
                          historyNote='', historyStale=False, impact=None)

    def graph_url(self):
        if self.graph_server is None:
            server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
            server.project = self
            self.graph_server = server
            threading.Thread(target=server.serve_forever, daemon=True).start()
        return 'http://' + addr(self.graph_server)

    def files(self):
        out = {}
        for name, filename in EXPORTS.items():
            try:
                s = (self.flow_dir/filename).stat()
                version = str(s.st_mtime_ns)+'-'+str(s.st_size) if s.st_size else ''
                modified = int(s.st_mtime * 1000)
            except OSError:
                version, modified = '', 0
            out[name] = dict(version=version, time=modified, url=self.graph_url()+KEY+filename)
        return out

    def has_flow(self):
        return (self.root / 'tools/flow.py').is_file()

    def read_impact(self):
        try:
            path = self.flow_dir / 'impact.json'
            with path.open(encoding='utf-8-sig') as stream:
                report = json.loads(stream.read(2_000_000))
            if isinstance(report, dict):
                return dict(report=report, time=int(path.stat().st_mtime * 1000))
        except FileNotFoundError:
            return None
        except (OSError, ValueError):
            pass
        return dict(error='The saved impact report could not be read.')

    def refresh(self, force):
        root = self.root
        if not root.is_dir():
            raise RuntimeError('Project folder unavailable. Reconnect it or choose another project.')
        use_flow = self.has_flow()
        beads = (root / '.beads').is_dir() or (root / '.beads').is_file()
        repo = (root / '.git').exists()
        data = {'error': '', 'impact': self.read_impact() if use_flow else None}
        if use_flow:
            try:
                output = flow(root, 'status')
                if not output:
                    raise RuntimeError('The project returned no workflow status.')
                data.update(raw=output, checked=now())
            except Exception as exc:
                data['error'] = str(exc)
        changed = data.get('raw', self.state['raw']) != self.state['raw']
        # Reuse history while the queue is unchanged. Manual refresh always bypasses this cache.
        if use_flow and not force and not changed and not self.state['historyError'] and self.last_history and time.monotonic()-self.last_history < 120:
            return data
        self.last_history = time.monotonic()
        notes = []
        kind, rows = '', []
        if beads:
            try:
                binary = self.binary or find_beads(root)
                if not binary:
                    raise RuntimeError('Cannot find bd. Use the project menu to locate bd.exe.')
                rows = issues(root, binary)
                kind = 'beads'
                if not use_flow:
                    try:
                        ready = {r['id'] for r in bd_rows(root, binary, ['ready'])}
                        data.update(raw=queue_text(rows, ready), checked=now())
                    except Exception as exc:
                        data['error'] = 'Could not refresh the ready queue. ' + str(exc)
            except Exception as exc:
                notes.append('Beads unavailable. ' + str(exc))
        if self.state['source'] == 'beads' and not kind:
            if not beads:
                notes.append('The .beads folder is unavailable.')
            if not use_flow:
                data['error'] = 'Cannot update the Beads queue.'
            return dict(data, historyError=' '.join(notes), historyStale=True)
        if not kind and repo:
            try:
                rows = git_history(root)
                kind = 'git'
            except Exception as exc:
                notes.append('Git history unavailable. ' + str(exc))
        if not kind and self.state['source'] == 'git':
            return dict(data, historyError=' '.join(notes) or 'Repository unavailable.', historyStale=True)
        if not kind:
            rows = validations(data.get('raw', ''))
            if rows:
                kind = 'validation'
        if not use_flow and kind != 'beads':
            data.update(raw='', checked=now())
        data.update(source=kind, history=rows, historyAt=now() if kind else 0,
                    historyError=' '.join(notes), historyStale=False,
                    historyNote='Beads queue' if kind == 'beads' and not use_flow else '')
        return data

    def start(self, verb, force=False):
        with LOCK:
            if self.job or (not force and verb == 'status' and time.monotonic()-self.attempt < 2):
                return
            self.job = verb
            if verb == 'status':
                self.attempt = time.monotonic()
            threading.Thread(target=self.run, args=(verb, force), daemon=True).start()

    def run(self, verb, force):
        try:
            if verb == 'status':
                changes = self.refresh(force)
            else:
                with LOCK:
                    before = self.files()['nx']['version']
                log = flow(self.root, 'graph')
                with LOCK:
                    after = self.files()['nx']['version']
                msg = ('Dependency graphs regenerated.' if before != after else 'The existing export is unchanged.') if after else 'No dependencies.html found in .studio/flow.'
                changes = dict(graphMessage=msg, graphOK=bool(after), graphLog=log, stamp=now(),
                               impact=self.read_impact())
        except Exception as exc:
            if verb == 'graph':
                changes = dict(graphMessage='Graph command failed.', graphOK=False,
                               graphLog=str(exc), stamp=now())
            else:
                changes = dict(error=str(exc), historyStale=bool(self.state['historyAt']),
                               historyError=str(exc))
        with LOCK:
            self.state.update(changes)
            self.job = ''


def register(root, binary=''):
    for p in PROJECTS.values():
        if root == p.root:
            return p
    p = Project(root, binary)
    PROJECTS[p.id] = p
    return p


def save():
    global NOTICE
    data = {'folders': [{'path':str(p.root), 'bd':p.binary} for p in PROJECTS.values()],
            'selected': str(PROJECTS[CURRENT].root) if CURRENT in PROJECTS else ''}
    try:
        PREFS.parent.mkdir(exist_ok=True, parents=True)
        tmp = PREFS.with_name('settings-'+secrets.token_hex(6)+'.tmp')
        tmp.write_text(json.dumps(data, indent=2), encoding='utf-8')
        tmp.replace(PREFS)
        NOTICE = ''
    except OSError as exc:
        NOTICE = 'Project list is temporary. Could not save preferences. ' + str(exc)


def startup(paths):
    global CURRENT, NOTICE
    if PREFS.is_file():
        try:
            info = json.loads(PREFS.read_text(encoding='utf-8-sig'))
            for item in info['folders']:
                root = Path(item['path'])
                if root.is_absolute():
                    p = register(root, item.get('bd', ''))
                    if str(root) == info.get('selected'):
                        CURRENT = p.id
        except (ValueError, TypeError, KeyError, OSError):
            NOTICE = 'Could not read saved folders. Re-add your trusted game folders.'
    for name in paths:
        root = Path(name).expanduser().resolve()
        if root.is_dir():
            CURRENT = register(root).id
        else:
            print('No such folder:', root)
    if not CURRENT:
        CURRENT = next(iter(PROJECTS), '')
    if paths and not NOTICE:
        save()


def browse(directory):
    script = """import tkinter as tk, json, sys
from tkinter import filedialog as fd
root=tk.Tk()
root.withdraw()
root.attributes('-topmost',True)
p=fd.askdirectory(parent=root,title='Select the trusted game project root',mustexist=True) if sys.argv[1]=='folder' else fd.askopenfilename(parent=root,title='Select the trusted Beads executable',filetypes=[('Beads','bd.exe bd')])
root.destroy()
print(json.dumps(p or ''))"""
    out, _ = command(HOME, [sys.executable, '-I', '-B', '-c', script, 'folder' if directory else 'bd'], 300)
    return json.loads(out)


def local_path(value):
    value = str(value).strip().strip('"')
    p = Path(value).expanduser()
    if not p.is_absolute() or value.startswith(('\\\\', '//')):
        raise ValueError('Enter an absolute local folder or file path.')
    return p.resolve()


def manage(action, payload, p):
    global CURRENT
    with LOCK:
        if action == 'switch':
            if payload.get('id') not in PROJECTS:
                raise ValueError('Project not found. Reload this page.')
            CURRENT = payload['id']
        elif action == 'add':
            root = local_path(payload.get('path', ''))
            if not root.is_dir() or root == root.parent:
                raise ValueError('Choose an existing project folder, not a drive root.')
            CURRENT = register(root).id
        elif action == 'binary':
            if p is None or p.job:
                raise ValueError('Wait for the current refresh to finish.')
            value = payload.get('path', '')
            if value:
                path = local_path(value)
                if path.name.lower() not in ('bd.exe', 'bd') or not path.is_file():
                    raise ValueError('Select the Beads application file named bd.exe or bd.')
                p.binary = str(path)
            else:
                p.binary = ''
            p.last_history = p.attempt = 0
            CURRENT = p.id
        elif action == 'forget':
            if p is None or p.job:
                raise ValueError('Wait for the current command to finish.')
            PROJECTS.pop(p.id)
            if p.graph_server:
                threading.Thread(target=close_server, args=(p.graph_server,), daemon=True).start()
            if CURRENT == p.id:
                CURRENT = next(iter(PROJECTS), '')
        else:
            raise ValueError('Unknown action.')
        save()
        return dict(url=KEY+(CURRENT+'/' if CURRENT else ''))


def close_server(server):
    server.shutdown()
    server.server_close()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, content=b'', mime='text/plain; charset=utf-8', policy=None):
        if isinstance(content, str):
            content = content.encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', mime)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        if policy:
            self.send_header('Content-Security-Policy', policy)
        self.send_header('Content-Length', str(len(content)))
        self.end_headers()
        try:
            self.wfile.write(content)
        except ConnectionError:
            pass

    def route(self):
        if not self.path.startswith(KEY):
            return None, None
        rest = self.path[len(KEY):]
        if '/' not in rest:
            return None, rest
        pid, verb = rest.split('/', 1)
        with LOCK:
            return (PROJECTS[pid], verb) if pid in PROJECTS else (None, None)

    def send_data(self, p):
        with LOCK:
            data = dict(projects=[dict(id=q.id, name=q.root.name, root=str(q.root)) for q in PROJECTS.values()],
                        notice=NOTICE, pid=p.id if p else '')
            if p:
                data.update(p.state, root=str(p.root), job=p.job, files=p.files(),
                            flow=p.has_flow(), bd=p.binary)
        self.reply(200, json.dumps(data), 'application/json')

    def do_POST(self):
        if self.server is not UI or self.headers.get('Host') != UI_ADDR or self.headers.get('Origin') != UI_URL or self.headers.get('X-Studio') != '1':
            return self.reply(403)
        p, verb = self.route()
        if p and verb in ('status', 'refresh', 'graph'):
            if verb == 'graph' and not p.has_flow():
                return self.reply(409)
            p.start('status' if verb == 'refresh' else verb, force=verb == 'refresh')
            return self.send_data(p)
        if verb not in ('add', 'switch', 'binary', 'forget', 'browse'):
            return self.reply(404)
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 16384:
                raise ValueError('Missing or oversized request.')
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError('Invalid project selection.')
            if verb == 'browse':
                try:
                    result = dict(path=browse(payload.get('kind') != 'binary'))
                except Exception:
                    result = dict(error='Folder picker unavailable. Paste the full path here instead.')
            else:
                result = manage(verb, payload, p)
        except (OSError, ValueError, TypeError, RuntimeError) as exc:
            result = dict(error=str(exc))
        self.reply(200, json.dumps(result), 'application/json')

    def do_GET(self):
        if self.headers.get('Host') != addr(self.server):
            return self.reply(403)
        if self.server is not UI:
            return self.export()
        p, verb = self.route()
        if verb == 'state':
            return self.send_data(p)
        if verb != '':
            return self.reply(404)
        if not p and CURRENT:
            self.send_response(302)
            self.send_header('Location', KEY+CURRENT+'/')
            self.send_header('Cache-Control','no-store')
            self.end_headers()
            return
        with LOCK:
            graph_url = p.graph_url() if p else "'none'"
        self.reply(200, (HOME/'index.html').read_bytes(), 'text/html; charset=utf-8',
                   "default-src 'none'; frame-ancestors 'none'; script-src 'unsafe-inline'; "
                   "style-src 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-src "
                   +graph_url+"; base-uri 'none'; form-action 'none'")

    def export(self):
        path = unquote(urlsplit(self.path).path)
        if path.startswith(KEY):
            rel = path[len(KEY):]
        elif path.startswith(('/static/', '/assets/')):
            rel = path[1:]
        else:
            return self.reply(404)
        if any(x in rel for x in ('..', ':', chr(92), chr(0), '%')) or rel.startswith('/'):
            return self.reply(403)
        types={'.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.json':'application/json','.css':'text/css','.wasm':'application/wasm'}
        folder = self.server.project.flow_dir
        f = folder/rel
        if rel not in EXPORTS.values():
            if f.suffix.lower() not in ('.js','.mjs','.css','.png','.webp','.jpeg','.jpg','.svg','.ico','.ttf','.woff','.woff2','.wasm','.gif','.eot','.json'):
                return self.reply(404)
            if f.suffix.lower()=='.json' and not rel.startswith(('assets/','static/','dependencies/')):
                return self.reply(404)
        try:
            if not f.resolve().is_relative_to(folder.resolve()) or not f.is_file():
                return self.reply(404)
            contents = f.read_bytes()
        except (ValueError, OSError):
            return self.reply(404)
        typ = types.get(f.suffix.lower()) or mimetypes.guess_type(f.name)[0] or 'application/octet-stream'
        self.reply(200, contents, typ, "frame-ancestors "+UI_URL+"; connect-src 'self' data: blob:; object-src 'none'; form-action 'none'")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', action='append', help='Trusted project folder. May be repeated.')
    parser.add_argument('--no-browser', action='store_true')
    opt = parser.parse_args()
    startup(opt.project or [])
    UI = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    UI_ADDR = addr(UI)
    UI_URL = 'http://' + UI_ADDR
    link = UI_URL+KEY+(CURRENT+'/' if CURRENT else '')
    print('Game development dashboard   |   ' + (str(PROJECTS[CURRENT].root) if CURRENT else 'Choose a project'))
    print('Keep this window open. Press Ctrl+C to stop the dashboard.')
    print(link, flush=True)
    if not opt.no_browser:
        try:
            webbrowser.open(link)
        except webbrowser.Error:
            pass
    try:
        UI.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        UI.server_close()
        for p in list(PROJECTS.values()):
            if p.graph_server:
                close_server(p.graph_server)
