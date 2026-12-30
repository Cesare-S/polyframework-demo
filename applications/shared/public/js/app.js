"use strict";
const $=id=>document.getElementById(id);
let session=null, pending=null;
const kind=document.body.dataset.app;
async function api(path,options={}){
  const headers=new Headers(options.headers||{});
  if(session) headers.set("X-CSRF-Token",session.csrf);
  const r=await fetch(path,{...options,headers,cache:"no-store"});
  const data=await r.json();
  if(!r.ok) throw Error(data.error||("HTTP "+r.status));
  return data;
}
function message(text){$("message").textContent=text;}
async function refresh(){
  const data=await api("/api/items");
  $("stock").textContent=data.stock===null?"":"Available stock: "+data.stock;
  $("items").replaceChildren();
  for(const row of data.items){
    const li=document.createElement("li"), button=document.createElement("button");
    button.textContent=row.label+" · "+row.ref; button.dataset.ref=row.ref;
    button.addEventListener("click",()=>inspect(row.ref).catch(e=>message(e.message)));
    li.append(button); $("items").append(li);
  }
}
async function inspect(ref){
  const data=await api("/api/items/"+encodeURIComponent(ref));
  $("result").textContent=data.state==="succeeded"?JSON.stringify(data.data,null,2):data.state;
  $("download").hidden=data.state!=="succeeded";
  $("download").href="/api/items/"+encodeURIComponent(ref)+"/download";
  return data.state;
}
async function signedIn(data){
  session=data; $("identity").textContent=data.owner;
  $("login-panel").hidden=true; $("workspace").hidden=false;
  await refresh();
}
function signedOut(){
  session=null; pending=null; $("workspace").hidden=true; $("login-panel").hidden=false;
  $("items").replaceChildren(); $("result").textContent=""; $("download").hidden=true; $("identity").textContent="";
}
$("login").addEventListener("submit",async e=>{
  e.preventDefault(); message("");
  try{await signedIn(await api("/api/login",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({user:$("user").value,password:$("password").value})}));}
  catch(err){message(err.message);}
});
$("logout").addEventListener("click",async()=>{
  try{await api("/api/logout",{method:"POST"});signedOut();message("");}catch(err){message(err.message);}
});
$("submit").addEventListener("submit",async e=>{
  e.preventDefault(); message(""); const button=$("submit-button");button.disabled=true;
  try{
    if(!pending){
      const headers={"X-Operation-Key":crypto.randomUUID()};
      let body;
      if(kind==="commerce"){headers["Content-Type"]="application/json";body=JSON.stringify({qty:Number($("qty").value)});}
      else{const file=$("file").files[0];if(!file)throw Error("Choose a file");headers["Content-Type"]=kind==="documents"?"application/pdf":"text/csv";headers["X-Label"]=$("label").value;body=file;}
      pending={method:"POST",headers,body};
    }
    const result=await api("/api/items",pending);pending=null;await refresh();
    for(let i=0;i<200;i++){const state=await inspect(result.ref);if(["succeeded","failed","cancelled","outcome_unknown"].includes(state))break;await new Promise(r=>setTimeout(r,150));}
  }catch(err){message(err.message+" (retry uses the same request)");}
  finally{button.disabled=false;}
});
$("discard").addEventListener("click",()=>{pending=null;message("Pending client request discarded; inspect existing items before submitting again.");});
api("/api/session").then(signedIn).catch(signedOut);
