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
