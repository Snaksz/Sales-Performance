"""
Build a self-contained interactive HTML dashboard from reports/metrics.json.

Output: dashboard/dashboard.html  (open directly in a browser — no server)

The dashboard is the browser-native equivalent of the Power BI / Tableau
deliverable: KPI tiles, revenue by region & product, monthly trend, top
customers, loss-making products, and discount-vs-margin — all rendered as
inline SVG with hover tooltips, a legend where needed, and light/dark support.
Colors use the validated, colorblind-safe dataviz palette.

Run:  python3 scripts/build_dashboard.py
"""

import os
import json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
METRICS = os.path.join(ROOT, "reports", "metrics.json")
OUT = os.path.join(ROOT, "dashboard", "dashboard.html")

with open(METRICS) as f:
    metrics = json.load(f)

DATA_JSON = json.dumps(metrics)

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sales Performance Dashboard</title>
<style>
  :root{
    --surface-1:#fcfcfb; --page:#f9f9f7; --text-primary:#0b0b0b;
    --text-secondary:#52514e; --muted:#898781; --grid:#e1e0d9;
    --baseline:#c3c2b7; --border:rgba(11,11,11,.10);
    --blue:#2a78d6; --aqua:#1baf7a; --yellow:#eda100; --green:#008300;
    --violet:#4a3aa7; --red:#e34948; --magenta:#e87ba4; --orange:#eb6834;
    --good:#0ca30c; --critical:#d03b3b;
  }
  @media (prefers-color-scheme: dark){
    :root{
      --surface-1:#1a1a19; --page:#0d0d0d; --text-primary:#fff;
      --text-secondary:#c3c2b7; --muted:#898781; --grid:#2c2c2a;
      --baseline:#383835; --border:rgba(255,255,255,.10);
      --blue:#3987e5; --aqua:#199e70; --yellow:#c98500; --green:#008300;
      --violet:#9085e9; --red:#e66767; --magenta:#d55181; --orange:#d95926;
      --good:#0ca30c; --critical:#d03b3b;
    }
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--page);color:var(--text-primary);
       font-family:system-ui,-apple-system,"Segoe UI",sans-serif;font-size:14px}
  header{padding:24px 28px 8px}
  h1{margin:0;font-size:22px;letter-spacing:-.02em}
  .sub{color:var(--text-secondary);margin-top:4px;font-size:13px}
  .wrap{padding:12px 28px 40px;max-width:1240px;margin:0 auto}
  .kpis{display:grid;grid-template-columns:repeat(6,1fr);gap:12px;margin:16px 0 8px}
  .kpi{background:var(--surface-1);border:1px solid var(--border);border-radius:12px;
       padding:14px 16px}
  .kpi .label{color:var(--text-secondary);font-size:12px}
  .kpi .value{font-size:24px;font-weight:700;margin-top:6px;letter-spacing:-.02em;
              font-variant-numeric:tabular-nums}
  .grid{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:16px}
  .card{background:var(--surface-1);border:1px solid var(--border);border-radius:12px;
        padding:16px 18px}
  .card.full{grid-column:1 / -1}
  .card h2{margin:0 0 2px;font-size:15px}
  .card .note{color:var(--muted);font-size:12px;margin-bottom:8px}
  svg{width:100%;height:auto;display:block;overflow:visible}
  .bar{transition:opacity .12s}
  .bar:hover{opacity:.82;cursor:default}
  .axis{fill:var(--muted);font-size:11px}
  .val{fill:var(--text-secondary);font-size:11px;font-variant-numeric:tabular-nums}
  .lbl{fill:var(--text-primary);font-size:12px}
  .grid-line{stroke:var(--grid);stroke-width:.8}
  .legend{display:flex;gap:18px;font-size:12px;color:var(--text-secondary);
          margin:2px 0 6px}
  .legend span{display:inline-flex;align-items:center;gap:6px}
  .dot{width:10px;height:10px;border-radius:3px;display:inline-block}
  .tip{position:fixed;pointer-events:none;background:var(--surface-1);
       border:1px solid var(--border);border-radius:8px;padding:6px 9px;font-size:12px;
       box-shadow:0 4px 14px rgba(0,0,0,.12);opacity:0;transition:opacity .08s;z-index:9}
  .tip b{font-variant-numeric:tabular-nums}
  footer{color:var(--muted);font-size:12px;padding:0 28px 28px;max-width:1240px;margin:0 auto}
  @media (max-width:900px){.kpis{grid-template-columns:repeat(2,1fr)}.grid{grid-template-columns:1fr}}
</style>
</head>
<body>
<header>
  <h1>Sales Performance &amp; Customer Insights</h1>
  <div class="sub">Jan 2023 – Dec 2024 · synthetic dataset · generated from <code>reports/metrics.json</code></div>
</header>
<div class="wrap">
  <div class="kpis" id="kpis"></div>
  <div class="grid">
    <div class="card"><h2>Revenue by Region</h2><div class="note">share of total in tooltip</div><div id="c-region"></div></div>
    <div class="card"><h2>Top 10 Products by Revenue</h2><div class="note">bar = revenue · margin in tooltip</div><div id="c-products"></div></div>
    <div class="card full"><h2>Monthly Revenue Trend</h2><div class="note">holiday peak in Nov–Dec; trough in Jan–Feb</div>
      <div class="legend"><span><i class="dot" style="background:var(--blue)"></i>Revenue</span><span><i class="dot" style="background:var(--aqua)"></i>Profit</span></div>
      <div id="c-monthly"></div></div>
    <div class="card"><h2>Top 10 Customers</h2><div class="note">lifetime revenue</div><div id="c-customers"></div></div>
    <div class="card"><h2>Profit Margin by Discount Depth</h2><div class="note">margin turns negative past 20%</div><div id="c-discount"></div></div>
    <div class="card"><h2>Products Losing Money</h2><div class="note">total profit — reprice or discontinue</div><div id="c-loss"></div></div>
    <div class="card"><h2>Revenue by Segment</h2><div class="note">68 Enterprise accounts = 75% of revenue</div><div id="c-segment"></div></div>
  </div>
</div>
<footer>Built with the validated colorblind-safe data-viz palette · SQL · Python · Excel · Markdown. See <code>reports/business_recommendations.md</code>.</footer>
<div class="tip" id="tip"></div>

<script>
const M = __DATA__;
const tip = document.getElementById('tip');
const money = v => {const a=Math.abs(v);
  return (v<0?'-':'')+'$'+(a>=1e6?(a/1e6).toFixed(2)+'M':a>=1e3?(a/1e3).toFixed(0)+'K':a.toFixed(0));};
function showTip(e,html){tip.innerHTML=html;tip.style.opacity=1;
  tip.style.left=(e.clientX+14)+'px';tip.style.top=(e.clientY+14)+'px';}
function hideTip(){tip.style.opacity=0;}
const NS='http://www.w3.org/2000/svg';
function el(tag,attrs={},txt){const n=document.createElementNS(NS,tag);
  for(const k in attrs)n.setAttribute(k,attrs[k]);if(txt!=null)n.textContent=txt;return n;}

/* ---- KPI tiles ---- */
(function(){
  const k=M.kpi, host=document.getElementById('kpis');
  const usd=v=>'$'+Math.round(v).toLocaleString();
  const tiles=[['Total Revenue',money(k.total_revenue)],['Total Profit',money(k.total_profit)],
    ['Profit Margin',k.profit_margin_pct+'%'],['Orders',k.orders.toLocaleString()],
    ['Avg Order Value',usd(k.avg_order_value)],['Customers',k.customers.toLocaleString()]];
  tiles.forEach(([l,v])=>{const d=document.createElement('div');d.className='kpi';
    d.innerHTML='<div class="label">'+l+'</div><div class="value">'+v+'</div>';host.appendChild(d);});
})();

/* ---- horizontal bar (single hue, sorted, direct labels) ---- */
function hbar(mount, rows, {value, label, color='var(--blue)', tip:tipfn}){
  rows=[...rows].sort((a,b)=>value(a)-value(b));         // smallest first -> largest on top
  const W=560, rh=30, pad=8, LW=150, RW=70;
  const H=rows.length*rh+pad*2;
  const max=Math.max(...rows.map(r=>Math.abs(value(r))))||1;
  const x0=LW, x1=W-RW, scale=v=>(v/max)*(x1-x0);
  const svg=el('svg',{viewBox:`0 0 ${W} ${H}`,role:'img'});
  rows.forEach((r,i)=>{
    const y=pad+i*rh, v=value(r), w=Math.max(2,Math.abs(scale(v)));
    svg.appendChild(el('text',{x:x0-8,y:y+rh/2+4,'text-anchor':'end',class:'lbl'},label(r)));
    const rect=el('rect',{x:x0,y:y+5,width:w,height:rh-14,rx:4,fill:v<0?'var(--critical)':color,class:'bar'});
    rect.addEventListener('mousemove',e=>showTip(e,tipfn(r)));
    rect.addEventListener('mouseleave',hideTip);
    svg.appendChild(rect);
    svg.appendChild(el('text',{x:x0+w+6,y:y+rh/2+4,class:'val'},money(v)));
  });
  mount.appendChild(svg);
}

/* ---- vertical bar for discount bands ---- */
function vbar(mount, rows, {value,label,tipfn}){
  const W=560,H=240,padB=34,padT=16,padL=16,padR=16,n=rows.length;
  const vals=rows.map(value), max=Math.max(...vals,5), min=Math.min(...vals,0);
  const y0=H-padB, yTop=padT, scale=v=>y0-((v-min)/(max-min))*(y0-yTop);
  const bw=(W-padL-padR)/n*0.6, gap=(W-padL-padR)/n;
  const svg=el('svg',{viewBox:`0 0 ${W} ${H}`});
  const zero=scale(0);
  svg.appendChild(el('line',{x1:padL,x2:W-padR,y1:zero,y2:zero,class:'grid-line',stroke:'var(--baseline)'}));
  rows.forEach((r,i)=>{
    const v=value(r), x=padL+i*gap+(gap-bw)/2, y=Math.min(scale(v),zero), h=Math.abs(scale(v)-zero);
    const col=v>15?'var(--good)':v<0?'var(--critical)':'var(--blue)';
    const rect=el('rect',{x,y,width:bw,height:Math.max(2,h),rx:4,fill:col,class:'bar'});
    rect.addEventListener('mousemove',e=>showTip(e,tipfn(r)));rect.addEventListener('mouseleave',hideTip);
    svg.appendChild(rect);
    svg.appendChild(el('text',{x:x+bw/2,y:v>=0?y-6:y+h+14,'text-anchor':'middle',class:'val'},v+'%'));
    svg.appendChild(el('text',{x:x+bw/2,y:H-12,'text-anchor':'middle',class:'axis'},label(r)));
  });
  mount.appendChild(svg);
}

/* ---- multi-series line (revenue + profit) ---- */
function lines(mount, rows){
  const W=1120,H=300,padL=64,padR=20,padT=16,padB=44;
  const xs=rows.map(r=>r.month);
  const maxV=Math.max(...rows.map(r=>r.total_revenue));
  const x0=padL,x1=W-padR,y0=H-padB,y1=padT;
  const X=i=>x0+(i/(rows.length-1))*(x1-x0);
  const Y=v=>y0-(v/maxV)*(y0-y1);
  const svg=el('svg',{viewBox:`0 0 ${W} ${H}`});
  for(let g=0;g<=4;g++){const v=maxV*g/4,y=Y(v);
    svg.appendChild(el('line',{x1:x0,x2:x1,y1:y,y2:y,class:'grid-line'}));
    svg.appendChild(el('text',{x:x0-10,y:y+4,'text-anchor':'end',class:'axis'},money(v)));}
  rows.forEach((r,i)=>{if(i%3===0)svg.appendChild(el('text',{x:X(i),y:H-16,'text-anchor':'middle',class:'axis'},r.month));});
  const path=(key,col)=>{let d='';rows.forEach((r,i)=>d+=(i?'L':'M')+X(i)+' '+Y(r[key])+' ');
    svg.appendChild(el('path',{d,fill:'none',stroke:col,'stroke-width':2}));
    rows.forEach((r,i)=>svg.appendChild(el('circle',{cx:X(i),cy:Y(r[key]),r:2.5,fill:col})));};
  path('total_revenue','var(--blue)');path('total_profit','var(--aqua)');
  // hover crosshair
  const hl=el('line',{y1:y1,y2:y0,class:'grid-line',stroke:'var(--baseline)',opacity:0});svg.appendChild(hl);
  const hit=el('rect',{x:x0,y:y1,width:x1-x0,height:y0-y1,fill:'transparent'});
  hit.addEventListener('mousemove',e=>{const b=svg.getBoundingClientRect();
    const px=(e.clientX-b.left)/b.width*W;let i=Math.round((px-x0)/(x1-x0)*(rows.length-1));
    i=Math.max(0,Math.min(rows.length-1,i));const r=rows[i];
    hl.setAttribute('x1',X(i));hl.setAttribute('x2',X(i));hl.setAttribute('opacity',1);
    showTip(e,'<b>'+r.month+'</b><br>Revenue '+money(r.total_revenue)+'<br>Profit '+money(r.total_profit));});
  hit.addEventListener('mouseleave',()=>{hl.setAttribute('opacity',0);hideTip();});
  svg.appendChild(hit);mount.appendChild(svg);
}

/* ---- render ---- */
hbar(document.getElementById('c-region'), M.region,{
  value:r=>r.total_revenue,label:r=>r.region,
  tip:r=>'<b>'+r.region+'</b><br>Revenue '+money(r.total_revenue)+'<br>Profit '+money(r.total_profit)+'<br>Margin '+r.margin_pct+'% · Share '+r.revenue_share_pct+'%'});

hbar(document.getElementById('c-products'), M.top_products,{
  value:r=>r.total_revenue,label:r=>r.product,
  tip:r=>'<b>'+r.product+'</b><br>Revenue '+money(r.total_revenue)+'<br>Units '+r.units_sold.toLocaleString()+'<br>Margin '+r.margin_pct+'%'});

hbar(document.getElementById('c-customers'), M.top_customers,{
  value:r=>r.lifetime_revenue,label:r=>r.customer_id,
  tip:r=>'<b>'+r.customer_id+'</b> ('+r.segment+')<br>Revenue '+money(r.lifetime_revenue)+'<br>Orders '+r.orders+' · AOV '+money(r.avg_order_value)});

lines(document.getElementById('c-monthly'), M.monthly);

vbar(document.getElementById('c-discount'), M.discount_bands,{
  value:r=>r.margin_pct,label:r=>r.discount_band,
  tipfn:r=>'<b>'+r.discount_band+' discount</b><br>Margin '+r.margin_pct+'%<br>Revenue '+money(r.revenue)});

hbar(document.getElementById('c-loss'), M.loss_products,{
  value:r=>r.total_profit,label:r=>r.product,color:'var(--critical)',
  tip:r=>'<b>'+r.product+'</b><br>Profit '+money(r.total_profit)+'<br>Avg discount '+r.avg_discount_pct+'% · Returns '+r.return_rate_pct+'%'});

hbar(document.getElementById('c-segment'), M.segment,{
  value:r=>r.total_revenue,label:r=>r.segment,color:'var(--violet)',
  tip:r=>'<b>'+r.segment+'</b><br>Revenue '+money(r.total_revenue)+'<br>'+r.customers+' customers · AOV '+money(r.avg_order_value)});
</script>
</body>
</html>
"""

html = HTML.replace("__DATA__", DATA_JSON)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w") as f:
    f.write(html)
print(f"Wrote dashboard -> {OUT}  ({len(html):,} bytes)")
