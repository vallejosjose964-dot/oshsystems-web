'use strict';
// Preserve deep links shared before the research library moved.
function routeLegacyLink(){
  const hash=location.hash;
  if (/^#[\w-]+$/.test(hash) && !document.getElementById(hash.slice(1))) {
    location.replace('./research.html'+hash);
  }
}
routeLegacyLink();
window.addEventListener('hashchange',routeLegacyLink);
const byId=id=>document.getElementById(id);
const point=byId('point');
function showPoint(){
  const data=point.selectedOptions[0].dataset;
  for(const key of ['action','status','error']) byId(key).textContent=data[key];
}
point.addEventListener('change',showPoint);
window.addEventListener('pageshow',showPoint);
const copy=byId('copy');
const zh=document.documentElement.lang==='zh-Hans';
copy.hidden=false;
copy.addEventListener('click',async()=>{
  const address=document.querySelector('.email');
  try {
    await navigator.clipboard.writeText(address.textContent);
    byId('notice').textContent=zh?'邮箱地址已复制。':'Email address copied.';
  } catch {
    const range=document.createRange();
    range.selectNodeContents(address);
    const selection=window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    byId('notice').textContent=zh?'请复制选中的邮箱地址。':'Copy the selected address.';
  }
});
