"use strict";
(() => {
    const panel = document.querySelector("#private");
    const app = panel.dataset.app;
    let token = sessionStorage.getItem("authorization");
    const message = panel.querySelector("output");
    const body = panel.querySelector("div");
    let timer;
    function element(parent, tag, text = "") {
        const node = document.createElement(tag);
        node.textContent = text;
        parent.append(node);
        return node;
    }
    function field(parent, label, type = "text") {
        const input = element(element(parent, "label", label), "input");
        input.type = type;
        return input;
    }
    function button(parent, label, action) {
        const b = element(parent, "button", label);
        b.type = "button";
        b.onclick = async () => {
            b.disabled = true;
            message.textContent = "";
            try { await action(); }
            catch (e) { message.textContent = e.message; }
            finally { b.disabled = false; }
        };
    }
    async function request(op, data, binary = false) {
        const headers = token ? {Authorization: token} : {};
        let body = data;
        if (data && !(data instanceof FormData)) {
            headers["Content-Type"] = "application/json";
            body = JSON.stringify(data);
        }
        const response = await fetch(op.startsWith("/") ? op : "/api/" + op,
            {method: data ? "POST" : "GET", headers, body, cache: "no-store"});
        if (response.status === 401 && token) signOut();
        if (!response.ok) throw Error(response.status + " · " + (await response.text()).slice(0,120));
        if (binary) return response.blob();
        return response.headers.get("content-type").includes("json") ? response.json() : response.text();
    }
    function signOut() {
        sessionStorage.removeItem("authorization");
        sessionStorage.removeItem("pending-order");
        token = null;
        render();
    }
    async function save(op, name) {
        const url = URL.createObjectURL(await request(op, null, true));
        const link = document.createElement("a");
        link.href = url;
        link.download = name;
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 30000);
    }
    function render() {
        clearTimeout(timer);
        body.replaceChildren();
        message.textContent = "";
        if (!panel.open) return;
        const tools = element(body,"section");
        if (!token) {
            const name = field(tools,"Username");
            const password = field(tools,"Password (12–72 bytes)","password");
            for (const [label,op] of [["Sign in","login"],["Register","register"]]) {
                button(tools,label,async () => {
                    const result = await request("/account/"+op,{name:name.value,password:password.value});
                    token = result.authorization;
                    sessionStorage.setItem("authorization",token);
                    render();
                });
            }
            return;
        }
        const history = element(body,"div");
        const result = element(body,"pre");
        async function refresh() {
            const tasks = await request("list");
            history.replaceChildren();
            element(history,"h2","My jobs");
            if (!tasks.length) element(history,"p","No submissions yet.");
            for (const task of tasks) {
                const row = element(history,"section");
                element(row,"strong",task.label);
                const suffix = "?id="+encodeURIComponent(task.id);
                button(row,"Status",() => track(task.id));
                button(row,"Download",async () => {
                    const meta = await request("result"+suffix);
                    await save("download"+suffix,meta.name);
                });
                button(row,"Original",() => save("original"+suffix,app==="shop"?"order.json":task.label));
                button(row,"Verify",async () => { result.textContent = JSON.stringify(await request("audit"+suffix),null,2); });
                button(row,"Cancel",async () => { await request("cancel"+suffix,{}); await track(task.id); });
                button(row,"Reprocess",async () => {
                    const next = await request("retry"+suffix,{});
                    await refresh();
                    await track(next.id);
                });
            }
        }
        async function track(id) {
            clearTimeout(timer);
            const state = await request("status?id="+id);
            message.textContent = state.state+" · attempt "+state.attempt+
                (state.finished_ms ? "" : " · "+(state.progress ?? 0)+"%");
            result.textContent = state.error;
            if (state.state==="succeeded") result.textContent = JSON.stringify(await request("result?id="+id),null,2);
            else if (!state.finished_ms && panel.open && token)
                timer = setTimeout(() => track(id).catch(e => message.textContent=e.message),1000);
        }
        button(tools,"Refresh",refresh);
        button(tools,"Sign out",async () => { await request("logout",{}); signOut(); });
        if (app==="shop") {
            const keyName = "pending-order";
            if (location.pathname==="/" || location.pathname.startsWith("/find/")) {
                button(tools,"Save quantities", async () => {
                    const items = {...await request("cart")};
                    for (const [id,qty] of cart) items[id]=qty;
                    result.textContent = JSON.stringify(await request("cart",{items}));
                });
                button(tools,"Clear cart",async () => { await request("cart",{items:{}}); result.textContent="Cart cleared"; });
            }
            button(tools,"My cart",async () => { result.textContent=JSON.stringify(await request("cart")); });
            button(tools,"Place saved order",async () => {
                const pending = JSON.parse(sessionStorage.getItem(keyName) || "null");
                const order = pending?.token===token ? pending : {token,key:crypto.randomUUID(),items:await request("cart")};
                if (!Object.keys(order.items).length) throw Error("Save quantities first.");
                sessionStorage.setItem(keyName,JSON.stringify(order));
                let placed;
                try { placed = await request("order",{key:order.key,items:order.items}); }
                catch (error) {
                    if (error.message.startsWith("422")) sessionStorage.removeItem(keyName);
                    throw error;
                }
                sessionStorage.removeItem(keyName);
                await refresh();
                await track(placed.job);
            });
            button(tools,"Order history",async () => { result.textContent=JSON.stringify(await request("orders"),null,2); });
        } else {
            const input = field(tools,"Files","file");
            input.multiple = true;
            input.accept = app==="docs" ? ".png,.pdf" : ".csv,.xlsx";
            const category = app==="bi" ? field(tools,"Category (optional)") : null;
            button(tools,"Upload", async () => {
                if (!input.files.length) throw Error("Choose a file first.");
                const form = new FormData();
                for (const file of input.files) form.append("file",file);
                const tasks = await request("upload?category="+encodeURIComponent(category?.value || "all"),form);
                await refresh();
                await track(tasks[0].id);
            });
        }
        refresh().catch(e => message.textContent=e.message);
    }
    panel.ontoggle = render;
})();
