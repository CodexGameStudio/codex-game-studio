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
    assert.equal(await read('document.querySelectorAll(".step").length'), 2);
    assert.equal(await read('document.querySelector("#config").open'), false);
    await choose('2D top-down');
    await choose('Pixel art');
    await choose('PC or Steam');
    await choose('Unity');
    assert.ok(await read('document.querySelector("#field-destination").hidden'));
    await click('#next');
    assert.ok(!await read('document.querySelector("#draft").textContent.includes("Steam")'));
    await click('#back');
    await click('#field-engine input[value="Help me choose"]');
    assert.ok(!await read('document.querySelector("#field-destination").hidden'));
    await click('#settings');
    await fits();
    await choose('Hybrid');
    await click('#cancel');
    await click('#settings');
    await choose('API');
    await choose('Every verification');
    await choose('Draft for me');
    await click('#apply');
    await click('#next');
    await fits();
    const draft = await read('document.getElementById("draft").textContent');
    for (const text of ['Steam', 'delegate', 'workers or tools', 'every full verification', 'approval',
                         '2D top-down', 'Pixel art', 'game bible', 'M0 to M100', 'Finish engine-independent setup', 'Do not enable or suggest Fast']) {
      assert.ok(draft.includes(text), text);
    }
    assert.ok(await read('document.getElementById("launch").hidden'));
    await click('#back');
    await click('#settings');
    await click('#reset');
    await click('#apply');
  }
  console.log('PASS planner settings, destination, mobile layout, roadmap and approval');
}
