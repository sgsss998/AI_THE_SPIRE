"use strict";
const G=id=>document.getElementById(id);
const tableData=[[["目标","确认达到","确认未达","未决或缺失","总登记数","确认达到占比(%)"],["进入第二幕","158","85","117","360","43.89%"],["赢下第二幕前两战","101","112","147","360","28.06%"],["到达第 26 层","28","165","167","360","7.78%"],["遇到第二幕首领","10","178","172","360","2.78%"],["进入第三幕","0","187","173","360","0.0%"]],[["累计环境步","类别","启动","胜","负","超时","胜率(%)"],["0","首战","32","10","0","22","31.25%"],["10240","首战","32","32","0","0","100.0%"],["25600","首战","32","32","0","0","100.0%"],["51200","首战","32","32","0","0","100.0%"],["76800","首战","32","32","0","0","100.0%"],["100352","首战","32","32","0","0","100.0%"],["10240","第一幕精英","9","2","7","0","22.22%"],["25600","第一幕精英","9","2","7","0","22.22%"],["100352","第一幕精英","9","0","9","0","0.0%"]],[["累计环境步","累计胜","累计负","累计结束场数","累计胜率(%)"],["512","8","7","15","53.33%"],["1024","18","14","32","56.25%"],["2048","37","26","63","58.73%"],["4096","90","38","128","70.31%"],["8192","249","43","292","85.27%"],["10240","353","44","397","88.92%"],["25600","1175","50","1225","95.92%"],["51200","2623","50","2673","98.13%"],["76800","4110","53","4163","98.73%"],["100352","5531","56","5587","99.0%"]]];
const charts=[
 ["progress","360 个训练开局","158/360 局确认进入第二幕，占 43.9%。另有 85 局确认失败、93 局未决、24 局缺失。未能确认结果的局面保留在分母里。"],
 ["validation","固定起点 · 无搜索","同一批 32 个首战起点，训练前 10 胜、22 次超时，10,240 步起五次全胜。另 9 个精英起点从 2 胜变成 0 胜，样本不足以判定整体战力变化。"],
 ["learning","196 批 · 累计采样","从首批 8 胜、7 负到累计 5,531 胜、56 负。训练时会重复遇到相同开局，这条曲线只描述首战练习过程。表格列出 10 个节点，下载数据含全部 196 批。"]
];
const controls=[...document.querySelectorAll("[data-v]")];
function choose(i){
 const [name,label,answer]=charts[i];
 controls.forEach((c,j)=>c.setAttribute("aria-pressed",String(i===j)));
 G("chart").src=G("full").href=G("chartLink").href=name+".svg";
 G("chart").alt=G("answer").textContent=answer;
 G("legend").textContent="2026.12.16 · "+label;
 G("csv").href=name+".csv";
 const t=G("table");t.replaceChildren();
 t.createCaption().textContent=label;
 const head=t.createTHead(), body=t.createTBody();
 tableData[i].forEach((v,k)=>{
  const tr=(k?body:head).insertRow();
  v.forEach((c,n)=>{const cell=document.createElement(!k||!n?"th":"td");cell.textContent=c;tr.append(cell);});
 });
}
controls.forEach((c,i)=>c.addEventListener("click",()=>choose(i)));
choose(0);
const toc=[...document.querySelectorAll("nav a")];
let last=-1;
function highlight(){
 const p=window.innerWidth<=800?145:85;
 let i=0;toc.forEach((link,k)=>{if(G(link.hash.slice(1)).getBoundingClientRect().top<=p)i=k});
 if(innerHeight+scrollY>=document.documentElement.scrollHeight-3)i=toc.length-1;
 if(last===i)return;
 for(const link of toc)link.removeAttribute("aria-current");
 toc[i].setAttribute("aria-current","location");last=i;
 if(innerWidth<=800){const nav=toc[i].parentElement;nav.scrollLeft=toc[i].offsetLeft-nav.clientWidth/2+toc[i].offsetWidth/2}
}
window.addEventListener("scroll",highlight,{passive:true});window.addEventListener("resize",highlight);highlight();
const src="https://raw.githubusercontent.com/sgsss998/AI_THE_SPIRE/refs/heads/codex/silent-a20-sa-r7/docs/calibration/r7/PROGRESS.md";
const alternate="https://api.github.com/repos/sgsss998/AI_THE_SPIRE/contents/docs/calibration/r7/PROGRESS.md?ref=codex%2Fsilent-a20-sa-r7";
const clean=s=>s.replace(/!\[.*?\]\([^)]+\)/g,"").replace(/\[([^\]]+)\]\([^)]+\)/g,"$1").replace(/[*\x60]/g,"").trim();
function readLog(md){
 if(!/^# .*静默猎手.*进度/m.test(md))throw Error("unexpected page");
 const stamp=md.match(/更新至\s*(\d{4})\s*年\s*(\d+)\s*月\s*(\d+)\s*日\s*(\d{1,2}):(\d{2})/);
 if(!stamp)throw Error("missing time");
 const [yr,mo,day,h,m]=stamp.slice(1).map(s=>s.padStart(2,"0"));
 const label=yr+"."+mo+"."+day+" "+h+":"+m+" 上海";
 const rows=md.replace(/\r/g,"").split(/^##\s+/m).slice(1,81).map(block=>{
  const [t,...lines]=block.split("\n");
  return [clean(t),clean(lines.join("\n").replace(/^###\s+/gm,"")).slice(0,3200)];
 }).filter(row=>row[0]&&row[1]);
 if(!rows.length||!label)throw Error("no records");
 return {label,rows};
}
let entries=[],shown=0,current="",lastFetch=0;
function more(){
 const end=Math.min(entries.length,shown+4);
 while(shown<end){
  const [title,detail]=entries[shown];
  const item=document.createElement("details"), head=document.createElement("summary"),para=document.createElement("p");
  item.open=shown===0;head.textContent=title;para.textContent=detail;item.append(head,para);G("entries").append(item);shown++;
 }
 G("more").hidden=shown>=entries.length;
}
G("more").onclick=more;
function display(log){
 if(current&&log.label<current)throw Error("old copy");
 if(log.label===current&&entries[0]?.[1]===log.rows[0][1]&&entries.length===log.rows.length)return;
 entries=log.rows;shown=0;current=log.label;
 G("stamp").textContent=current;G("headline").textContent=entries[0][0].replace(/^\d+\s*月\s*\d+\s*日\s*/,"");
 const text=entries[0][1].split(/\n\s*\n/)[0].trim();
 G("brief").textContent=text.length<=180?text:text.slice(0,180).replace(/。[^。]*$/,"。")+(text.slice(0,180).includes("。")?"":"…");
 G("entries").replaceChildren();more();
}
const fallback="# 静默猎手 A20 研发进度\n\n更新至 2026 年 12 月 16 日 23:32（上海时间） · [历次原版校准](LATEST.md) · [原版字段核验](round4/FIELD_COVERAGE.md) · [原版动作核验](round2/REPORT.md)\n\n**当前保留 G0。** 第一幕选牌有改善迹象，尚无法确认学习策略优于固定跳过。战斗模型的三条学习路线也未证明超过母本。战外排序在训练分区优于固定开局加路线，对更强的营火和商店规则还没有可信优势。\n\n## 12 月 16 日恢复整局研发\n\n首轮在训练分区比较同一开局的不同决策，记录每小时可判定的独立开局和胜负分歧。第一幕将联合考虑选路、拿牌、升级和购物。已有 360 个训练开局中，原联合策略确认 158 个进入第二幕，六种策略事后取并集为 197 个。后者仅用于寻找可挽回的案例。旧商店批次保持暂停，未新增模型晋升。\n\n## 12 月 16 日阶段暂停，商店对照保存至完整分支\n\n第二幕首家商店已完成 133 个货架的 266 次购买预演，覆盖 92 个不同训练开局。每次各在独立副本上核对卡牌或药水、实际价格、库存和原局不变。102 个货架的进店金币足够买下两件商品，首笔交易不同的路线可能以相同资产离店。\n\n随后登记 266 条购买分支。暂停时已保存并核验 60 份完整记录，另外 206 条未启动。60 份中有 51 条改选后实际推演，最终阵亡 30 条、后续未决 21 条。另 9 条在核实交易后复用相同的旧轨迹，原先阵亡 6 条、未决 3 条。两种购买都已核对的货架有 29 个，另 2 个只核到一边，102 个还没有后续记录。未决和未启动分别保留。\n\n本次暂停时没有正在写入的分支。尚无法判断先买牌和先买药谁更好。战斗模型、默认策略与评测隔离保持不变，没有新增训练更新、独立晋升或原版正式验收。\n\n## 12 月 16 日存储预检通过，恢复商店对照\n\n已扩大开发试验的存储额度。存档和模型保留，预检仍预留检查点、临时副本和故障记录，旧回执按原额度验真。六个新进程已核实相同的 G0 参数。扩容前后对 87,072 份原有实验文件和检查点逐一计算摘要，汇总一致。原实验没有被清理或重跑。\n\n第二幕的 149 次首笔决策中，133 次既有可核价的卡也有可核价的药水，且旧请求可追溯。正在验证实际入账、药水栏位置和后续选择。对照仅使用已登记的训练路径，尚无新模型、正式晋升或原版验收成绩。\n\n## 12 月 16 日实测首笔删牌能否提高生存率\n\n固定战斗模型、战斗搜索预算和后续规则。122 条删牌路径全部启动，原策略随后一战确认获胜 71 条，删牌后 75 条。走到整条路线末尾，原策略阵亡 80 条、未决 42 条，删牌后阵亡 76 条、未决 46 条。两边都未确认通过第二幕。\n\n同一开局只计预先登记的第一条改选路线，84 对中，下一战确认获胜从 49 增至 51，未决从 20 减至 19。确认率差 +2.38 个百分点，按游戏配对的 95% 区间为 −4.76 至 +8.33 个百分点。双方都能判定的 61 对中，挽回 3 场、损失 1 场。余下 23 对至少一方未决。\n\n还原至最初的 360 个训练游戏，以原学习排序决定第一幕，71 局实际触发删牌。确认到达第 26 层从 28 增至 29，未决从 167 增至 170。见第二幕首领从 10 减至 9。保留原策略，暂不默认先删牌。下一步核对相同货架上买卡和买药的机会成本。这一轮没有更新神经网络。\n";
display(readLog(fallback));
async function refresh(){
 const btn=G("refresh"),info=G("sync");
 if(btn.disabled)return;
 btn.disabled=true;info.textContent="正在核对 GitHub 记录…";
 try{
  for (const url of [src,alternate]){
   const ab=new AbortController(),timer=setTimeout(()=>ab.abort(),8000);
   try{
    const res=await fetch(url,{signal:ab.signal,cache:"no-store",referrerPolicy:"no-referrer",credentials:"omit",headers:url===src?{}:{Accept:"application/vnd.github.raw+json"}});
    if(!res.ok)continue;
    const md=await res.text();if(md.length>2000000)continue;
    display(readLog(md));
    info.textContent="已核对 GitHub · "+current;
    info.dataset.failed="false";return;
   }catch{}finally{clearTimeout(timer)}
  }
  info.dataset.failed="true";info.textContent="暂未连接 GitHub，显示 "+current+" 的记录";
 }finally{btn.disabled=false;lastFetch=Date.now()}
}
G("refresh").onclick=refresh;
refresh();
setInterval(()=>{if(!document.hidden)refresh()},600000);
document.addEventListener("visibilitychange",()=>{if(!document.hidden&&Date.now()-lastFetch>=600000)refresh()});
