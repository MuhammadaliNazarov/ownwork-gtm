// Screenshots the site (desktop and mobile) and submits the demo form once. Run by site_check.py.
import {mkdir, rm} from 'node:fs/promises';
import {createRequire} from 'node:module';
const require = createRequire(import.meta.url);
const {chromium} = require(process.env.CTM_PLAYWRIGHT || 'playwright');
const url = process.env.SITE_URL;
await mkdir('proof', {recursive: true});
for (const shot of ['site.png', 'site-mobile.png']) await rm('proof/' + shot, {force: true});  // a failed run leaves no stale proof
const browser = await chromium.launch();
const problems = [];
for (const [name, viewport] of [['site', {width: 1440, height: 900}], ['site-mobile', {width: 390, height: 844}]]) {
  const page = await (await browser.newContext({viewport, deviceScaleFactor: name === 'site' ? 1 : 2})).newPage();
  page.on('pageerror', e => problems.push(e.message));
  page.on('requestfailed', r => problems.push('failed ' + r.url()));
  await page.goto(url + '/', {waitUntil: 'networkidle'});
  for (const img of await page.$$('img')) {
    if (!(await img.evaluate(i => i.complete && i.naturalWidth > 0))) problems.push('broken image');
  }
  if (name === 'site') {
    await page.fill('[name=name]', 'Test Person');
    await page.fill('[name=email]', 'test@example.com');
    await page.fill('[name=company]', 'Test Co');
    await page.click('button[type=submit]');
    await page.waitForFunction(() => document.getElementById('form-status').classList.contains('ok'));
  }
  await page.locator('.term').scrollIntoViewIfNeeded();
  await page.waitForSelector('.term.done');  // the router log has finished typing, so the shot shows whole lines
  await page.evaluate(() => scrollTo({top: 0, behavior: 'instant'}));
  await page.waitForTimeout(500);  // let the mascot's bubble settle
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1);
  if (overflow) problems.push(name + ': horizontal overflow');
  await page.screenshot({path: `proof/${name}.png`, fullPage: true});
  console.log('wrote proof/' + name + '.png');
}
await browser.close();
if (problems.length) { console.error(problems.join('\n')); process.exit(1); }
