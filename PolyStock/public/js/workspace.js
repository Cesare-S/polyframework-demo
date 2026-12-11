'use strict';

const main = document.querySelector('#main');
const model = JSON.parse(document.querySelector('#view-model').dataset.model);
const { page, csrf, flash, data } = model;
const currency = new Intl.NumberFormat('en-US', {style: 'currency', currency: 'USD'});
const numbers = new Intl.NumberFormat('en-US');
const money = cents => currency.format(Number(cents) / 100);
const count = value => numbers.format(Number(value));
const plainMoney = cents => (Number(cents) / 100).toFixed(2);
const status = (label, variant = '') => el('span', {class: `tag ${variant}`}, label);
const stockStatus = product => !product.active ? status('Inactive', 'off')
  : Number(product.stock) <= Number(product.threshold) ? status('Low stock', 'low') : status('In stock');

const titles = {
  dashboard: ['Overview', 'Monitor inventory, sales and recommended replenishment.'],
  products: ['Products', 'Manage your catalog, pricing and stock thresholds.'],
  suppliers: ['Suppliers', 'Maintain supplier contacts and product relationships.'],
  inventory: ['Inventory', 'Record stock movements and review inventory balances.'],
  sales: ['Sales', 'Record sales and view completed transactions.'],
  analytics: ['Analytics', 'Review sales velocity, unusual demand and 28-day forecasts.'],
  imports: ['Imports', 'Review CSV records before adding them to the workspace.'],
  reports: ['Reports', 'Review and download sales and inventory reports.'],
};

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value !== undefined && value !== null && value !== false) node.setAttribute(key, value === true ? '' : String(value));
  }
  node.append(...children.flat().filter(value => value !== null && value !== undefined));
  return node;
}
function link(label, href, className) {
  return el('a', {href, class: className}, label);
}
function route(path, values = {}) {
  const query = new URLSearchParams(Object.entries(values).filter(([, value]) => value !== null && value !== undefined && value !== ''));
  return query.size ? `${path}?${query}` : path;
}
function button(label, className = '', type = 'submit') {
  return el('button', {class: className, type}, label);
}
function hidden(name, value) { return el('input', {type: 'hidden', name, value}); }
function field(label, name, value = '', options = {}) {
  return el('label', {}, label, el('input', {name, value, ...options}));
}
function textArea(label, name, value) {
  return el('label', {}, label, el('textarea', {name, maxlength: 2000}, value ?? ''));
}
function select(label, name, options, value, required = false) {
  return el('label', {}, label, el('select', {name, required}, options.map(([key, text]) =>
    el('option', {value: key, selected: String(key) === String(value ?? '')}, text))));
}
function productSelect(label, items, selected, name = 'product_id', all = false) {
  return select(label, name, [[all ? 0 : '', all ? 'All products' : 'Choose a product'], ...items.map(product =>
    [product.id, `${product.name} · ${product.sku}`])], selected, !all);
}
function form(path, children, options = {}) {
  const method = options.method ?? 'post';
  return el('form', {action:path, method, class:options.className ?? 'form', enctype:options.enctype},
    method === 'post' ? hidden('csrf', csrf) : null, children);
}
function actions(...children) { return el('div', {class:'actions'}, children); }
function fields(...children) { return el('div', {class:'fields'}, children); }
function card(title, ...children) { return el('section', {class:'card'}, el('h2', {}, title), ...children); }
function split(className, ...children) { return el('div', {class:`split ${className}`}, children); }
function notice(kind, message) {
  return el('p', {class:`notice ${kind}`, role: kind === 'error' ? 'alert' : 'status'}, message);
}
function table(headers, rows, empty = 'No records to display.') {
  if (!rows.length) return el('p', {class:'empty'}, empty);
  return el('div', {class:'table-wrap', tabindex:0}, el('table', {},
    el('thead', {}, el('tr', {}, headers.map(label => el('th', {scope:'col'}, label)))),
    el('tbody', {}, rows.map(row => el('tr', {}, row.map(value => el('td', {}, value ?? '—')))))));
}
function header(title, description, control = null) {
  return el('div', {class:'page-head'}, el('div', {}, el('h1', {}, title), el('p', {}, description)), control);
}
function period(path, from, to, ...extra) {
  return form(path, [...extra, field('From','from',from,{type:'date',required:true}),
    field('To','to',to,{type:'date',required:true}), button('Apply','secondary')], {method:'get',className:'toolbar'});
}
function optionButton(path, action, values, label, style = 'secondary') {
  return form(path, [hidden('action', action), ...Object.entries(values).map(([key, value]) => hidden(key, value)),
    button(label, style)], {className:'inline'});
}

function authentication() {
  const creating = page === 'register';
  const content = el('section', {class:'card'},
    el('a', {class:'brand',href:'/'}, el('span',{class:'brand-icon','aria-hidden':true},'▦'), 'PolyStock'),
    el('h1', {}, creating ? 'Create your account' : 'Sign in'),
    el('p', {class:'muted'}, creating ? 'Use the registration code from your workspace administrator.' : 'Access your inventory workspace.'),
    flash ? notice(flash.kind, flash.message) : null,
    form(creating ? '/register' : '/login', [
      creating ? field('Full name','name','',{required:true,maxlength:100,autocomplete:'name'}) : null,
      field('Email','email','',{type:'email',required:true,maxlength:254,autocomplete:'email'}),
      field('Password','password','',{type:'password',required:true,minlength:12,maxlength:72,autocomplete:creating?'new-password':'current-password'}),
      creating ? field('Registration code','code','',{type:'password',required:true,autocomplete:'off'}) : null,
      button(creating ? 'Create account' : 'Sign in'),
    ]),
    el('p', {}, creating ? 'Already a member? ' : 'New to the workspace? ',
      link(creating ? 'Sign in' : 'Register', creating ? '/login' : '/register')));
  main.replaceChildren(content);
}

function overview() {
  const metrics = [
    ['▤', 'Inventory value', money(data.metrics.value)],
    ['◇', 'Active products', count(data.metrics.products)],
    ['↗', 'Period revenue', money(data.metrics.revenue)],
    ['▧', 'Period sales', count(data.metrics.sales)],
  ];
  const trend = el('canvas', {role:'img', 'aria-label':'Daily sales revenue in US dollars'});
  const categories = el('canvas', {role:'img', 'aria-label':'Active products per category'});
  main.append(
    el('div', {class:'metrics'}, metrics.map(([symbol,label,value]) => el('div',{class:'metric'},
      el('span',{class:'metric-mark','aria-hidden':true},symbol), el('span',{class:'metric-label'},label), el('strong',{},value)))),
    split('', card('Sales over time', el('div',{class:'chart-area'},trend)),
      card('Products by category', el('div',{class:'chart-area'},categories),
        el('ul',{class:'category-legend'},data.categories.map((row,index) =>
          el('li',{},el('span',{class:`swatch swatch-${index}`,'aria-hidden':true}), `${row.name} (${row.total})`))))),
    split('split-even',
      card('Top-selling products', table(['Product','Units','Revenue'],data.top.map(row => [row.name,count(row.units),money(row.revenue)]),'No sales during this period.')),
      card(`Low stock (${count(data.metrics.low)})`, table(['SKU','Product','Available','Minimum'],data.low.map(row => [row.sku,row.name,status(row.stock,'low'),row.threshold]),'All active products are above their minimum.'))),
    card('Replenishment suggestions', data.forecast ? el('p',{class:'caption'}, `Forecast through ${data.forecast}.`) : null,
      table(['SKU','Product','28-day demand','Suggested order'], data.suggestions.map(row => [row.sku,row.name,row.predicted_28d,row.suggested_units]),
        data.forecast ? 'No products currently need replenishment in this snapshot.' : 'Refresh forecasts in Analytics to generate suggestions.'),
      link('Open analytics', '/analytics')));
  if (typeof Chart === 'undefined') {
    trend.replaceWith(el('p',{class:'empty'},'Sales chart unavailable.'));
    categories.replaceWith(el('p',{class:'empty'},'Category chart unavailable.'));
    return;
  }
  const motion = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  new Chart(trend, {type:'line', data:{
    labels:data.series.map(row=>row.day.slice(5)), datasets:[{label:'Revenue',
      data:data.series.map(row=>Number(row.revenue)/100), borderColor:'#385bea', backgroundColor:'#385bea1f', fill:true,
      tension:.27, pointRadius:data.series.length > 50 ? 0 : 2, pointHoverRadius:5}]},
    options:{maintainAspectRatio:false,animation:motion,plugins:{legend:{display:false}},scales:{
      x:{grid:{display:false},ticks:{maxTicksLimit:8}},y:{beginAtZero:true,ticks:{callback:value=>currency.format(value)}}}}});
  if (data.categories.some(row=>Number(row.total)>0)) {
    new Chart(categories, {type:'doughnut',data:{labels:data.categories.map(row=>row.name),datasets:[{
      data:data.categories.map(row=>row.total),backgroundColor:['#385bea','#19a79c','#8456ed','#ffa746','#ef6d91'],
      borderWidth:3,borderColor:'#fff'}]},options:{cutout:'69%',maintainAspectRatio:false,animation:motion,plugins:{legend:{display:false}}}});
  } else categories.replaceWith(el('p',{class:'empty'},'Add products to see the category distribution.'));
}

function products() {
  const categoryOptions = data.categories.map(row=>[row.id,row.name]);
  const filter = form('/products', [
    field('Search','q',data.search,{type:'search',placeholder:'Name or SKU'}),
    select('Category','category',[[0,'All categories'],...categoryOptions],data.category),
    select('Sort','sort',[['name','Name'],['sku','SKU'],['stock','Lowest stock'],['price','Highest price']],data.sort),
    button('Filter','secondary'),
  ], {method:'get',className:'toolbar'});
  const params = {q:data.search,category:data.category,sort:data.sort};
  const pager = el('div',{class:'pagination'},
    el('span',{},`${count(data.total)} products · Page ${data.page} of ${data.pages}`),
    data.page > 1 ? link('Previous',route('/products',{...params,page:data.page-1}),'button secondary') : null,
    data.page < data.pages ? link('Next',route('/products',{...params,page:data.page+1}),'button secondary') : null);
  const edit = data.edit;
  const editor = form('/products', [hidden('action','save'), edit ? hidden('id',edit.id) : null,
    fields(field('SKU','sku',edit?.sku,{required:true,maxlength:40}),field('Product name','name',edit?.name,{required:true,maxlength:120})),
    textArea('Description','description',edit?.description),
    select('Category','category_id',[['','Choose a category'],...categoryOptions],edit?.category_id,true),
    fields(field('Purchase price','cost',edit ? plainMoney(edit.cost_cents) : '',{required:true,inputmode:'decimal',placeholder:'0.00'}),
      field('Sale price','price',edit ? plainMoney(edit.price_cents) : '',{required:true,inputmode:'decimal',placeholder:'0.00'}),
      field('Minimum stock','threshold',edit?.threshold ?? 0,{type:'number',min:0,max:1000000,required:true})),
    actions(button(edit?'Save changes':'Add product'), edit ? link('Cancel','/products','button secondary') : null)]);
  main.append(split('management',
    card('Product catalog',filter,table(['SKU','Product','Category','Price','Stock','Status'],data.rows.map(row=>
      [row.sku,link(row.name,route('/products',{...params,page:data.page,edit:row.id})),row.category,money(row.price_cents),row.stock,stockStatus(row)])),pager),
    card(edit ? 'Edit product' : 'New product',editor,
      edit?.active ? optionButton('/products','deactivate',{id:edit.id},'Deactivate product','danger') : null)));
}

function suppliers() {
  const edit = data.edit;
  const editor = form('/suppliers', [hidden('action','save'), edit ? hidden('id',edit.id) : null,
    field('Supplier name','name',edit?.name,{required:true,maxlength:120}),
    field('Email','email',edit?.email,{type:'email',required:true,maxlength:254}),
    field('Phone','phone',edit?.phone,{type:'tel',maxlength:40}),
    actions(button(edit?'Save changes':'Add supplier'),edit?link('Cancel','/suppliers','button secondary'):null)]);
  main.append(split('management',
    card('Supplier directory',table(['Supplier','Email','Phone','Products','Status'],data.rows.map(row=>
      [link(row.name,route('/suppliers',{edit:row.id})),row.email,row.phone||'—',row.products,row.active?status('Active'):status('Inactive','off')]))),
    card(edit?'Edit supplier':'New supplier',editor,
      edit?.active ? optionButton('/suppliers','deactivate',{id:edit.id},'Deactivate supplier','danger') : null)));
  if (edit) main.append(card('Supplied products',
    table(['SKU','Product','Action'],data.supplied.map(row=>[row.sku,row.name,optionButton('/suppliers','unlink',
      {supplier_id:edit.id,product_id:row.id},'Remove')])),
    edit.active ? form('/suppliers',[hidden('action','link'),hidden('supplier_id',edit.id),
      productSelect('Product',data.products.filter(product=>!data.supplied.some(row=>row.id===product.id))),
      button('Link product','secondary')],{className:'toolbar'}) : null));
}

function inventory() {
  const movement = form('/inventory',[
    productSelect('Product',data.products),
    fields(select('Movement','direction',[['in','Stock in'],['out','Stock out']],'in',true),
      field('Units','quantity','',{type:'number',required:true,min:1,max:1000000})),
    field('Note','note','',{required:true,maxlength:200}),actions(button('Record movement'))]);
  main.append(split('management',card('Stock balances',table(['SKU','Product','Available','Minimum','Status'],data.balances
    .map(row=>[row.sku,row.name,row.stock,row.threshold,stockStatus(row)]))),card('Record a movement',movement)),
  card('Movement history',period('/inventory',data.from,data.to,productSelect('Product',data.filterProducts,data.product,'product',true)),
    table(['Date (UTC)','SKU','Product','Units','Note'],data.rows.map(row=>
      [row.occurred_at.slice(0,16),row.sku,row.name,status(row.delta > 0 ? `+${row.delta}` : row.delta,row.delta > 0 ? '' : 'off'),row.note])),
    el('p',{class:'caption'},'Shows up to 100 movements in the selected period.')));
}

function sales() {
  const lines = el('div',{class:'line-items'});
  const add = button('Add product line','secondary','button');
  function addLine() {
    const remove = button('Remove','text-button','button');
    const line = el('div',{class:'line-item'},productSelect('Product',data.products,undefined,'product_id[]'),
      field('Units','quantity[]',1,{type:'number',min:1,max:1000000,required:true}),remove);
    remove.addEventListener('click',()=>{ if (lines.children.length>1) line.remove(); add.disabled=false; });
    lines.append(line);
    add.disabled = lines.children.length>=20;
  }
  add.addEventListener('click',addLine);
  addLine();
  const entry = data.products.length ? form('/sales',[lines,actions(add,button('Record sale'))])
    : el('p',{class:'empty'},'Add active products before recording a sale.');
  main.append(split('management',
    card('Sales history',period('/sales',data.from,data.to),table(['Sale','Date','Source','Units','Total'],
      data.rows.map(row=>[link(`#${row.id}`,route('/sales',{id:row.id,from:data.from,to:data.to})),row.sold_on,row.source,row.quantity,money(row.total)])),
      el('p',{class:'caption'},'Shows up to 100 sales in the selected period.')),
    card('New sale',entry)));
  if (data.detail) main.append(card(`Sale #${data.detail.id}`,el('p',{class:'caption'},`${data.detail.sold_on} · ${data.detail.source}${data.detail.external_ref ? ' · '+data.detail.external_ref : ''}`),
    table(['SKU','Product','Units','Unit price','Line total'],data.items.map(row=>[row.sku,row.name,row.quantity,money(row.unit_cents),money(row.total)]))));
}

function imports() {
  const upload = form('/imports',[hidden('action','preview'),
    select('Record type','kind',[['products','Products'],['sales','Historical sales']],'products',true),
    field('CSV file','csv',undefined,{type:'file',accept:'.csv,text/csv',required:true}),actions(button('Preview file'))],
  {enctype:'multipart/form-data'});
  main.append(split('management',card('Upload CSV',upload),card('CSV format',
    el('p',{class:'caption'},'Use comma-separated UTF-8 data with the exact header and one record per line. Limit 256 KiB and 100 data rows.'),
    el('p',{},'Products ',el('code',{},data.headers.products.join(','))),
    el('p',{},'Historical sales ',el('code',{},data.headers.sales.join(','))),
    el('p',{class:'caption'},'Use a shared sale reference and date for multiple lines. Historical sales leave current stock unchanged.'))));
  const preview = data.preview;
  if (preview) {
    const productRows = preview.kind==='products';
    const headers = productRows?['SKU','Name','Description','Category ID','Cost','Price','Minimum']:['Sale reference','Date','SKU','Units','Unit price'];
    const rows = preview.rows.map(row=>productRows?[...row.slice(0,4),money(row[4]),money(row[5]),row[6]]:
      [row[0],row[1],row[5],row[3],money(row[4])]);
    main.append(card('Import preview',el('p',{class:'caption'},`${rows.length} valid · ${preview.errors.length} invalid`),
      table(headers,rows,'No valid rows to preview.'),
      preview.errors.length ? table(['Line','Issue'],preview.errors.map(row=>[row.line,row.message]))
        : optionButton('/imports','confirm',{token:preview.token},'Confirm import','')));
  }
  main.append(card('Import history',table(['Type','Records','Imported (UTC)'],
    data.history.map(row=>[row.kind,row.records,row.imported_at.slice(0,16)]),'No CSV imports have been completed.')));
}

function analytics() {
  const refresh = form('/analytics',[button('Refresh forecasts')],{className:'inline'});
  const caption = data.asOf ? `Forecast through ${data.asOf}. Sales shown cover the last 28 complete days of the snapshot.`
    : 'Refresh to estimate demand and calculate replenishment suggestions.';
  main.append(card('Forecast snapshot',el('p',{class:'caption'},caption),refresh,
    table(['SKU','Product','28-day units sold','Trend','Unusual days','28-day demand','Suggested order'],
      data.rows.map(row=>[row.sku,row.name,count(row.units),row.trend_pct===null?'—':`${row.trend_pct}%`,
        row.predicted_28d===null?'—':row.anomaly_days,row.predicted_28d===null?'Insufficient history':row.predicted_28d,
        row.suggested_units===null?'—':row.suggested_units]),'No active products to analyze.'),
    el('p',{class:'caption'},'Forecasts require 56 days of history and at least four selling days in the last eight weeks. The table shows up to 200 products.')));
}

function reports() {
  const params = {kind:data.kind,from:data.from,to:data.to};
  main.append(card('Report options',period('/reports',data.from,data.to,
    select('Report','kind',[['sales','Sales report'],['inventory','Inventory report']],data.kind,true)),
    actions(link('Download CSV',route('/reports/csv',params),'button'),link('Download PDF',route('/reports/pdf',params),'button secondary'))),
  card(data.kind==='sales'?'Sales report':'Inventory report',
    data.kind==='inventory'?el('p',{class:'caption'},'Balances and value reflect current stock. Receipts and issues use the selected period.'):null,
    table(data.headers,data.rows),data.hasMore?el('p',{class:'caption'},'Preview shows the first 50 rows. Download the report for the full selection.'):null));
}

function mount() {
  document.title = `PolyStock | ${titles[page]?.[0] ?? (page === 'login' ? 'Sign in' : 'Register')}`;
  if (page === 'login' || page === 'register') {
    authentication();
    return;
  }

  document.querySelector(`[data-nav="${page}"]`)?.setAttribute('aria-current','page');
  document.querySelector('#logout')?.append(hidden('csrf',csrf));
  const pages = {dashboard:overview, products, suppliers, inventory, sales, imports, analytics, reports};
  main.replaceChildren(header(...titles[page],page==='dashboard'&&!data.inputError?period('/',data.from,data.to):null));
  if (flash) main.append(notice(flash.kind,flash.message));
  if (data.inputError) {
    main.append(notice('error',data.inputError),
      link('Clear filters',page==='dashboard'?'/':`/${page}`));
    return;
  }
  pages[page]();
}

try {
  mount();
} catch (error) {
  main.replaceChildren(notice('error','The workspace could not render this page. Reload and try again.'));
  console.error(error);
} finally {
  main.setAttribute('aria-busy','false');
}
document.addEventListener('submit', event => {
  if (event.target.method !== 'post' || !event.submitter) return;
  const submitter = event.submitter;
  queueMicrotask(() => {
    submitter.disabled = true;
    submitter.textContent = 'Working…';
  });
});
window.addEventListener('pageshow', event => { if (event.persisted) window.location.reload(); });
