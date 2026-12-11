'use strict';

const assert = require('node:assert/strict');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const base = process.env.POLYSTOCK_URL || 'http://127.0.0.1:8080';
const email = process.env.POLYSTOCK_TEST_EMAIL;
const password = process.env.POLYSTOCK_TEST_PASSWORD;

async function testWorkspace() {
  assert.ok(email && password, 'Set credentials for a test workspace member.');
  const browser = await chromium.launch({headless:true});
  try {
    const page = await browser.newPage({viewport:{width:1440,height:960}});
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('console', message => { if (message.type() === 'error') errors.push(message.text()); });
    await page.goto(base);
    await page.getByLabel('Email').fill(email);
    await page.getByLabel('Password').fill(password);
    await page.getByRole('button',{name:'Sign in'}).click();
    await page.getByRole('heading',{name:'Overview'}).waitFor();
    await page.locator('canvas').first().waitFor();
    assert.equal(await page.locator('canvas').count(),2);
    assert.ok(await page.evaluate(() => Array.from(document.querySelectorAll('canvas')).every(canvas => Chart.getChart(canvas))));
    if (process.env.POLYSTOCK_SCREENSHOT) await page.screenshot({path:process.env.POLYSTOCK_SCREENSHOT, animations:'disabled'});
    for (const section of ['Products','Suppliers','Inventory','Sales','Analytics','Imports','Reports']) {
      await page.getByRole('navigation',{name:'Workspace'}).getByRole('link',{name:section}).click();
      await page.getByRole('heading',{name:section, exact:true}).waitFor();
    }
    await page.getByRole('navigation',{name:'Workspace'}).getByRole('link',{name:'Products'}).click();
    await page.getByLabel('Search').fill('DEMO-050');
    await page.getByRole('button',{name:'Filter'}).click();
    await page.getByText('DEMO-050',{exact:true}).waitFor();
    assert.equal(await page.locator('tbody tr').count(),1);
    await page.setViewportSize({width:390,height:844});
    await page.getByRole('navigation',{name:'Workspace'}).getByRole('link',{name:'Overview'}).click();
    await page.getByRole('heading',{name:'Overview'}).waitFor();
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
    await page.getByRole('button',{name:'Sign out'}).click();
    await page.getByRole('heading',{name:'Sign in'}).waitFor();
    assert.deepEqual(errors,[]);
    console.log('PASS Chromium desktop and mobile, navigation, sign-in, filtering, charts and sign-out');
  } finally {
    await browser.close();
  }
}

testWorkspace().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
