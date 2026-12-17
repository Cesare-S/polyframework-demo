import chromium from "@sparticuz/chromium";
import {chromium as driver} from "playwright-core";
import assert from "node:assert/strict";
import {randomBytes} from "node:crypto";
const browser=await driver.launch({args:chromium.args,executablePath:await chromium.executablePath()});
try {
    for (const [port,file] of [[9081,null],[9082,"document-management/storage/scan.pdf"],[9083,"business-intelligence/storage/sales.xlsx"]]) {
        const page=await browser.newPage({viewport:{width:390,height:840}});
        page.setDefaultTimeout(10000);
        const errors=[];
        page.on("pageerror",error=>errors.push(String(error)));
        page.on("response",response=>{if(response.status()>=400)console.log(response.url(),response.status());});
        await page.goto("http://127.0.0.1:"+port+"/");
        const area=page.locator("#private");
        const click=name=>area.getByRole("button",{name,exact:true}).click();
        await area.locator("summary").click();
        await area.getByLabel("Username").fill(randomBytes(6).toString("hex"));
        await area.getByLabel(/Password/).fill(randomBytes(12).toString("hex"));
        await click("Register");
        await area.getByText("My jobs").waitFor();
        if (file) {
            await area.getByLabel("Files").setInputFiles(file);
            await click("Upload");
        } else {
            await page.getByLabel("Quantity of Trail pack").fill("1");
            await click("Save quantities");
            await area.locator("pre").getByText(/1/).waitFor();
            await click("Place saved order");
        }
        await area.getByText(/succeeded/).waitFor();
        const [download]=await Promise.all([page.waitForEvent("download"),click("Download")]);
        assert.equal(await download.failure(),null);
        assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
        await click("Verify");
        await area.getByText(/"label"/).waitFor();
        await click("Sign out");
        await area.getByLabel("Username").waitFor();
        console.log("PASS",port,download.suggestedFilename(),errors);
        assert.deepEqual(errors,[]);
        await page.close();
    }
} finally { await browser.close(); }
