// Runs in the disposable Chromium tab shared by the template smoke tests.
import assert from 'node:assert/strict';
import { setTimeout as wait } from 'node:timers/promises';

export async function testSetup(call) {
  const read = async expression => {
    const reply = await call('Runtime.evaluate', { expression, returnByValue: true });
    if (reply.exceptionDetails) throw new Error(reply.exceptionDetails.exception?.description);
    return reply.result.value;
  };
  const click = selector => read('document.querySelector(' + JSON.stringify(selector) + ').click()');
  const choose = value => click('input[value="' + value + '"]');
  await call('Page.navigate', { url: new URL('../site/setup.html', import.meta.url).href });
  for (let i = 0; i < 100; i++) {
    if (await read('document.querySelector("#next")?.hidden === false')) break;
    await wait(50);
  }
  for (const width of [320, 1366]) {
    await call('Emulation.setDeviceMetricsOverride', { width, height: 820, mobile: false, deviceScaleFactor: 1 });
    const fits = async () => assert.ok(await read('document.documentElement.scrollWidth <= innerWidth'));
    await fits();
    await choose('API');
    await choose('Balanced');
    assert.match(await read('document.getElementById("summary").innerText'), /One chat/);
    await choose('Pro');
    await choose('Full review');
    await click('#next');
    await fits();
    await choose('PC or Steam');
    await choose('Hybrid');
    await choose('Draft for me');
    await click('#next');
    await fits();
    const draft = await read('document.getElementById("draft").textContent');
    for (const text of ['Steam', 'delegate', 'departments', 'every full verification', 'approval']) {
      assert.ok(draft.includes(text), text);
    }
    assert.ok(await read('document.getElementById("launch").hidden'));
    await click('#back');
    await click('#reset');
    await click('#back');
  }
  console.log('PASS planner presets, mobile layout, browser-only handoff and approval');
}
