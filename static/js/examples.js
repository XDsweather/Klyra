(()=>{
const $=s=>document.querySelector(s),ru=document.documentElement.lang==="ru";
const samples = ru ? [
 ["Можно отгрузить 500 м трубы с отсрочкой на 45 дней?","Только по полной предоплате.","Просрочено 313 757 000 сум при лимите 50 000 000 сум. На складе 4 783 м.","Продажи|Склад|Архив"],
 ["Предоставить BQT отсрочку на 60 дней?","Нужно письменное разрешение.","Долг превысил лимит на 92 628 900 сум. Проверены пункты 4 и 7 договора.","Продажи|Склад|Договор"],
 ["Где есть чёрная куртка «Арктика» размера L?","В центре и Зарафшане.","В центре 3 штуки, в Зарафшане 1. Цена со скидкой 552 000 сум.","Магазины|Акции"]
] : [
 ["Suv Tarmoq 500 m quvur soʻradi. 45 kunga nasiyaga beraylikmi?","Faqat 100% oldindan toʻlov bilan.","Muddati oʻtgan qarz 313 757 000 soʻm. Limit 50 000 000 soʻm. Omborda 4 783 m quvur bor.","Savdo|Ombor|Arxiv"],
 ["BQT buyurtmasini 60 kunlik muddat bilan beraylikmi?","Direktorning yozma ruxsati kerak.","Qarz limitdan 92 628 900 soʻmga oshgan. Shartnomaning 4 va 7-bandlari tekshirildi.","Savdo|Ombor|Shartnoma"],
 ["Qora «Arktika» kurtkasi L oʻlchamda qayerda bor?","Markazda va Zarafshonda bor.","Markazda 3 ta, Zarafshonda 1 ta. Qishki chegirma bilan narxi 552 000 soʻm.","Filiallar|Aksiyalar"]
];
const tabs=[...document.querySelectorAll(".tabs button")];
tabs.forEach((tab,i)=>tab.onclick=()=>{
  tabs.forEach(b=>b.setAttribute("aria-pressed",String(b===tab)));
  const [q,a,d,src]=samples[i];
  $(".seq").textContent="0"+(i+1)+" / 03";
  $("#sample-question").textContent=q;
  $("#sample-title").textContent=a;
  $("#sample-detail").textContent=d;
  $(".sources").replaceChildren(...src.split("|").map(s=>Object.assign(document.createElement("span"),{textContent:s})));
});
tabs[0].click();
})();
