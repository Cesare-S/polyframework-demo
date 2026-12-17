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
const cart = new Map();
const currency = cents => (cents/100).toFixed(2) + " €";
if (location.pathname === "/" || location.pathname.startsWith("/find/")) {
    const input = add(tools,"input","");
    input.placeholder = "Product or category";
    add(tools,"button","Search").onclick = () => {
        if (input.value.trim()) location.href="/find/"+encodeURIComponent(input.value.trim());
    };
    const quote = add(tools,"button","Demo checkout");
    quote.disabled=true;
    quote.onclick=()=>location.href="/quote/"+Array.from(cart, item=>item.join("x")).join(",");
    for (const row of rows) {
        const card=add(results,"article","");
        add(card,"small",row.category+" · "+row.stock+" available");
        add(card,"h2",row.name);
        add(card,"p",currency(row.price));
        const count=add(card,"input","");
        Object.assign(count,{type:"number",min:0,max:row.stock,value:0});
        count.setAttribute("aria-label","Quantity of "+row.name);
        count.oninput=()=>{
            if (count.checkValidity() && +count.value>0) cart.set(row.id,+count.value);
            else cart.delete(row.id);
            quote.disabled=!cart.size;
            quote.textContent="Demo checkout ("+cart.size+")";
        };
    }
} else for (const row of rows) {
    const card=add(results,"article","");
    add(card,"h2",row.name);
    add(card,"b",row.related ? row.related+" related orders" : row.qty+" units · "+currency(row.cents));
}
if (!rows.length) add(results,"p","No matching items.");
