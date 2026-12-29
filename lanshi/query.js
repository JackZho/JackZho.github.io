const fs=require('fs');
const contents=fs.readFileSync('揽时.html','utf8');
const [data,main]=[...contents.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
eval(data+main.slice(0,main.indexOf("'use strict';"))+`
const pad=n=>String(n).padStart(2,'0');
for(const x of archive.slice(0,60)){
 const delta=timeSensitivity('16:59',t=>estimate('2026-10-20',t,x.品牌,x.区,x.地址));
 if(delta.shifted){console.log(x.地址,x.品牌,delta.range);break}
}
`);
