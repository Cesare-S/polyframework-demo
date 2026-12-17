import chromium from "@sparticuz/chromium";
import {chromium as driver} from "playwright-core";
import assert from "node:assert/strict";
const browser=await driver.launch({args:chromium.args,executablePath:await chromium.executablePath()});
try {
    const page=await browser.newPage();
    page.setDefaultTimeout(5000);
    const errors=[];
    page.on("pageerror",error=>errors.push(String(error)));
    for (const width of [390,1280]) {
        await page.setViewportSize({width,height:850});
        for (const [port,link,selector,expected] of [
            [8081,"/","article",6],[8081,"/suggestions","article",2],
            [8082,"/","article",3],[8082,"/preview/3","article pre",1],
            [8083,"/","article",2],[8083,"/report/1","progress",28]]) {
            await page.goto("http://127.0.0.1:"+port+link);
            assert.equal(await page.locator(selector).count(),expected);
            assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),link);
            if(port===8081 && link==="/") {
                await page.getByLabel("Quantity of Trail pack").fill("2");
                await page.getByText("Demo checkout",{exact:false}).click();
                await page.getByText(/170.00 total/).waitFor();
            }
            if(port===8082 && link==="/") {
                await page.locator("input").fill("450");
                await page.getByRole("button").click();
                await page.waitForURL("**/search/450");
                assert.equal(await page.locator("article").count(),3);
            }
            if(port===8083 && link==="/") {
                await page.locator("select").first().selectOption({label:"retail"});
                await page.locator("button").first().click();
                await page.waitForURL("**/retail");
                assert.equal(await page.locator("progress").count(),14);
                const [file]=await Promise.all([page.waitForEvent("download"),page.getByText("Export JSON").click()]);
                assert.equal(await file.failure(),null);
            }
            console.log("PASS",width,port,link);
        }
    }
    assert.deepEqual(errors,[]);
} finally { await browser.close(); }
