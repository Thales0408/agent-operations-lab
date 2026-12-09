/* Test the actual inline UI script with a minimal DOM, zero browser/network. */
const assert=require('node:assert/strict'), fs=require('node:fs'), vm=require('node:vm');
const html=fs.readFileSync('docs/demo/index.html','utf8');
const scripts=[...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)];
assert.equal(scripts.length,2);
const trace=JSON.parse(scripts[0][2]);
assert.deepEqual(trace.cases.map(c=>c.gate.delivery), ['blocked','blocked','blocked','ready']);
function node(){return {children:[],attrs:{},textContent:'',append(...x){this.children.push(...x)},replaceChildren(...x){this.children=x},addEventListener(k,f){this[k]=f},setAttribute(k,v){this.attrs[k]=v}};}
const els=Object.fromEntries(['trace','badge','heading','lead','casesTitle','resultTitle','foot','language','cases','cards','json'].map(x=>[x,node()]));
els.trace.textContent=scripts[0][2];
const document={documentElement:{},querySelector:s=>els[s.slice(1)],getElementById:s=>els[s],createElement:node};
vm.runInNewContext(scripts[1][2],{document});
assert.equal(document.documentElement.lang,'pt-BR');
assert.equal(els.cases.children.length,4);
for(const [i,status] of ['Deve esperar','Deve esperar','Deve esperar','Pode avançar'].entries()){
 els.cases.children[i].click();
 assert.equal(els.cards.children[0].children[1].textContent,status);
 assert.equal(els.cards.children[1].children[1].textContent,'Pode avançar');
 assert.equal(els.cases.children[i].attrs['aria-pressed'],'true');
}
els.language.click();
assert.equal(document.documentElement.lang,'en');
assert.equal(els.cards.children[0].children[1].textContent,'Ready');
console.log('Static demo: four scenarios, independent task, bilingual switch and recorded JSON verified in simulated DOM.');
