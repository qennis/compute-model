const t=document.body.innerText.replace(/\s+/g,' ');
const g=(re)=>{const m=t.match(re);return m?m[0].slice(0,80):''};
const q=[...t.matchAll(/[^。；;]{0,24}\d[\d,.]*\s*(?:台|套|张|块|卡|组|节点)[^。；;]{0,20}/g)].slice(0,5).map(m=>m[0]).join(' || ');
const c=[...new Set([...t.matchAll(/昇腾|910[BC]?|英伟达|NVIDIA|H20|H800|A800|A100|L40S?|4090|5090|RTX|寒武纪|海光|沐曦|摩尔线程|天数|燧原|昆仑|NPU/g)].map(m=>m[0]))].join(',');
t.slice(0,50)+' || '+g(/采购人[:：]?\S*/)+' || AMT '+g(/金额[^。]{0,30}/)+' || QTY '+q+' || CHIP '+c
