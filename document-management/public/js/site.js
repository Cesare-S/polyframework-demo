"use strict";
const source = document.querySelector("#data");
const rows = JSON.parse(source.textContent);
source.hidden = true;
const results = document.querySelector("#results");
const tools = document.querySelector("#tools");
function add(parent, tag, text) {
    const node = document.createElement(tag);
    node.textContent = text;
    parent.append(node);
    return node;
}
if (location.pathname==="/" || location.pathname.startsWith("/search/")) {
    const input=add(tools,"input","");
    input.placeholder="Search the library";
    add(tools,"button","Search").onclick=()=>{
        if (input.value.trim()) location.href="/search/"+encodeURIComponent(input.value.trim());
    };
}
for (const row of rows) {
    const card=add(results,"article","");
    add(card,"small",row.category || "Unclassified");
    add(card,"h2",row.name || row.status || "Extracted text");
    if (row.total) add(card,"b",row.total+" documents");
    if (row.tags) add(card,"p",row.tags);
    if (row.keywords) add(card,"p",row.pages+" pages · "+row.keywords);
    if (row.content) add(card,"pre",row.content);
    if (row.id && row.status==="ready") add(card,"a","Read preview").href="/preview/"+row.id;
    else if (row.id) add(card,"b",row.status);
}
if (!rows.length) add(results,"p","No documents found.");
