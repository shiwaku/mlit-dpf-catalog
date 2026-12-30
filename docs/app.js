"use strict";
const $=id=>document.getElementById(id);
const {info,rows,formats}=window.CATALOG;
const dataFields={
 catalog_id:"カタログID",provider:"管理機関",area:"対象地域",year:"対象年",sync_frequency:"連携周期",last_update:"最終更新",
 evidence:"取得根拠",actual_data:"実データ",bulk:"全国取得",sample_source:"標本出典",sample_at:"標本日時",other_sample:"別経路",attributes:"属性",example:"属性例",lat_lon:"緯度経度",z_depth:"標高・深度",crs:"座標系",geometry:"形状",resolution:"解像度",format:"配布形式",download_url:"本体URL",size:"容量",license:"利用条件",redistribution:"再配布",commercial:"商用",source_url:"原典・入口"
};
const norm=v=>String(v).normalize("NFKC").toLowerCase();
const make=(kind,value,cls="")=>{
 const el=document.createElement(kind);
 el.textContent=value??"未確認";el.className=cls;return el;
};
const sorters={
 count:(a,b)=>info.showcase?["高","中","低"].indexOf(a.confidence)-["高","中","低"].indexOf(b.confidence):b.data_count-a.data_count,
 id:(a,b)=>a.dataset_id.localeCompare(b.dataset_id),
 name:(a,b)=>a.dataset.localeCompare(b.dataset,"ja"),
 score:(a,b)=>(b.score??-1)-(a.score??-1)||(a.rank??999)-(b.rank??999)
};
const index=new Map(rows.map(r=>[r,norm(Object.values(r).join(" "))]));
function filter(opts){
 const parts=norm(opts.q).trim().split(/\s+/);
 return rows.filter(r=>parts.every(t=>index.get(r).includes(t)) &&
 ["catalog","access","category"].every(k=>!opts[k]||opts[k]===r[k]) &&
 (!opts.format||r[opts.format]==="○") &&
 (!opts.sample||({dpf:r.sample_count>0,other:r.other_sample!=="未確認",no:r.sample_count===0,top:r.score!=null})[opts.sample]))
 .sort(sorters[opts.sort]);
}
function detail(r){
 const dl=document.createElement("dl");
 const field=(label,value,href)=>{
  const dd=make("dd",href?"":value);
  if(href){const a=make("a",value);a.href=href;a.rel="noreferrer";dd.append(a)}
  dl.append(make("dt",label),dd);
 };
 if(r.reason)field("採点根拠",r.reason+"（確度 "+r.confidence+"）");
 if(r.points)field("採点内訳",r.points);
 field("対応関係",r.category);
 if(r.repository!=="-")field("関連実装",r.repository,"https://github.com/shiwaku/"+encodeURIComponent(r.repository));
 field("分析案",r.analysis);field("原典の選択",r.alternative);field("前処理",r.processing);
 field("変換適性",formats.map(k=>k+" "+r[k]).join("　"));
 for(const [k,v] of Object.entries(dataFields))if(k in r)field(v,r[k],k==="source_url"&&/^https:\/\//.test(r[k])?r[k]:null);
 return dl;
}
function draw(){
 const opts=Object.fromEntries(["q","catalog","access","category","format","sample","sort"].map(k=>[k,$(k).value]));
 const result=filter(opts);
 $("total").textContent=result.length+" / "+rows.length+(info.showcase?" テーマ":" データセット");
 $("rows").replaceChildren(...result.map(r=>{
  const block=document.createElement("details"),sm=document.createElement("summary"),title=make("div","","name");
  title.append(make("b",r.dataset),make("small",r.catalog+"　/　"+r.dataset_id));
  sm.append(make("span",r.score!=null?r.score+"点":"","score"),title,make("em",r.access+" ・ "+r.category),make("span",info.showcase?"確度 "+r.confidence:(r.data_count??"未確認").toLocaleString("ja-JP")+" 件","count"));
  block.append(sm);
  block.ontoggle=()=>{if(block.open&&block.children.length===1)block.append(detail(r))};
  return block;
 }));
 if(!result.length)$("rows").append(make("p","一致するデータがありません。検索語や絞り込み条件を減らしてください。"));
}
for(const k of ["catalog","category","access","format"]){
 const values=k==="format"?formats:[...new Set(rows.map(r=>r[k]))].sort((a,b)=>a.localeCompare(b,"ja"));
 for(const v of ["",...values])$(k).add(new Option(v||"すべて",v));
}
$("date").textContent=info.source+"　"+new Date(info.at).toLocaleDateString("ja-JP",{timeZone:"Asia/Tokyo"})+"　／　"+info.catalogs+"カタログ　／　"+info.datasets+"データセット";
if(info.showcase){
 $("date").textContent="独自評価　／　2026年9月26日 保存分　／　38カタログ・190件から選んだ30テーマ";
 $("theme").textContent="分野";
 $("note").textContent="DPFの標本を確認できたのは地盤情報の保存分です。変換適性は原典が手に入る場合の技術評価です。";
 $("legend").textContent="点数は検証の優先度を、確度はその根拠の強さを示します。";
 $("bycount").textContent="確度が高い順";
 $("onlytop").hidden=true;
}
$("filters").oninput=draw;
$("filters").onreset=()=>setTimeout(draw,0);
$("filters").onsubmit=e=>e.preventDefault();
draw();
