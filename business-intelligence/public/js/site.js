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
function money(cents) {
    return (Number(cents)/100).toLocaleString("en-IE",{style:"currency",currency:"EUR"});
}
function download(data) {
    const link=add(tools,"a","Export JSON");
    link.href=URL.createObjectURL(new Blob([JSON.stringify(data)],{type:"application/json"}));
    link.download="analysis.json";
}
if (Array.isArray(rows)) {
    for (const row of rows) {
        const card=add(results,"article","");
        add(card,"small",row.created);
        add(card,"h2",row.name);
        if (row.summary) {
            add(card,"b",money(row.summary.total)+" · "+row.summary.count+" rows");
            add(card,"p","Next day estimate "+money(row.summary.forecast));
            continue;
        }
        const category=add(card,"select","");
        for (const name of ["all",...row.categories]) add(category,"option",name);
        const dates=["From","Through"].map(label=>{
            const field=add(card,"label",label+" ");
            const input=add(field,"input","");
            input.type="date";
            add(card,"br","");
            return input;
        });
        add(card,"button","Analyze").onclick=()=>{
            location.href=["/report",row.id,dates[0].value||"0001-01-01",dates[1].value||"9999-12-31",category.value].join("/");
        };
    }
} else {
    download(rows);
    for (const [label,value] of [["Revenue",rows.total],["Daily mean",rows.average],
        ["Standard deviation",rows.spread],["Next trading day",rows.forecast]]) {
        const card=add(results,"article","");
        add(card,"small",label);
        add(card,"h2",money(value));
    }
    const plot=add(results,"article","");
    plot.style.gridColumn="1 / -1";
    const max=rows.series.reduce((m,r)=>Math.max(m,Math.abs(r.cents)),1);
    for (const row of rows.series.slice(-90)) {
        add(plot,"b",row.day+" · "+money(row.cents)+(row.anomaly?" · Outlier":""));
        const bar=add(plot,"progress","");
        bar.max=max;
        bar.value=Math.abs(row.cents);
    }
    add(plot,"p","Absolute daily amounts · Last 90 active days");
}
