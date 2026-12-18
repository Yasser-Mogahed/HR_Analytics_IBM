import json
import streamlit.components.v1 as components
_HTML = """<style>
body{margin:0;font-family:Inter,system-ui,sans-serif;color:#e6ebf5}
.g{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px}
.k{padding:20px 22px;border-radius:14px;background:linear-gradient(160deg,rgba(255,255,255,.07),rgba(255,255,255,.02));border:1px solid rgba(255,255,255,.1);transition:transform .25s,border-color .25s}
.k:hover{transform:translateY(-4px);border-color:rgba(59,139,240,.7)}
.v{font:700 34px 'Space Grotesk',sans-serif;letter-spacing:-.02em}.l{font-size:13px;color:#8b97ab;margin-top:4px}
</style><div class=g id=g></div><script>
const items=__ITEMS__;const g=document.getElementById('g');
items.forEach(it=>{g.insertAdjacentHTML('beforeend',`<div class=k><div class=v data-t=${it.v}>0</div><div class=l>${it.l}</div></div>`)});
document.querySelectorAll('.v').forEach((el,i)=>{const it=items[i],t=+el.dataset.t,s=performance.now();
(function f(n){const p=Math.min(1,(n-s)/1400),e=1-Math.pow(1-p,3);el.textContent=(it.pre||'')+(t*e).toLocaleString(undefined,{minimumFractionDigits:it.d||0,maximumFractionDigits:it.d||0})+(it.suf||'');if(p<1)requestAnimationFrame(f)})(s)});
</script>"""
def render(items, height=120):
    components.html(_HTML.replace("__ITEMS__", json.dumps(items)), height=height)
