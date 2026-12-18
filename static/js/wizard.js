import {post} from "./workspace.js";
const tr=(a,b)=>window.KlyraI18n.getLang()==="ru"?b:a;
export function wizard(){
  const box=document.querySelector("#main-content");
  const agentLabels=Object.entries({sales:tr("Savdo","Продажи"),warehouse:tr("Ombor","Склад"),
    archive:tr("Arxiv","Архив"),reporter:tr("Hisobot","Отчёты"),marketing:tr("Marketing","Маркетинг")});
  box.innerHTML=`<section class="panel" style="max-width:640px;margin:4vh auto;border-radius:12px">
    <div class="panel-body"><form id="wizard" class="form-field" style="gap:18px">
    <small id="step"></small><h2 style="margin:0"></h2>
    <div class="form-field">
      <label>${tr("Biznes nomi","Название бизнеса")}<input class="form-input" name="name" required maxlength="100"></label>
      <label>${tr("Faoliyat turi","Тип бизнеса")}<select class="form-select" name="kind">
      ${["Zavod","Doʻkon","Kafe","Xizmat","Boshqa"].map((k,i)=>'<option value="'+k+'">'+tr(k,["Завод","Магазин","Кафе","Услуги","Другое"][i])+'</option>').join("")}</select></label>
      <label>${tr("Shahar","Город")}<input name="city" class="form-input" maxlength="80"></label>
      <label>${tr("Filiallar soni","Число филиалов")}<input name="branches" type="number" class="form-input" min="1" max="10000" required value="1"></label>
      <label>${tr("Ish vaqti","Часы работы")}<input class="form-input" name="hours" value="09:00–21:00"></label>
    </div>
    <div class="form-field" hidden>
      <label>XLSX, CSV, DOCX, PDF · 12 MB<input class="form-input" name="files" type="file" multiple accept=".xlsx,.csv,.pdf,.docx"></label>
      <small>${tr("Fayllarni faqat egasi koʻradi. Katalog uchun Excel ustunlari","Документы доступны владельцу. Столбцы каталога Excel")}<br>name, category, price, stock, description</small>
    </div>
    <div class="form-field" hidden>${agentLabels.map(([key,label])=>'<label style="padding:8px"><input type="checkbox" name="agents" value="'+key+'" checked> '+label+'</label>').join("")}</div>
    <span role="alert"></span>
    <div style="display:flex;flex-wrap:wrap;gap:8px"><button type="button" id="back" class="btn">${tr("Ortga","Назад")}</button>
    <button type="button" class="btn btn-ghost" id="skip">${tr("Keyinroq","Позже")}</button>
    <button type="submit" style="margin-left:auto" class="btn btn-primary" id="next"></button></div>
    </form></div></section>`;
  const f=box.querySelector("form"), pages=f.querySelectorAll("div.form-field"),error=f.querySelector("[role=alert]");
  let step=0, created=false, files=[];
  const show=n=>{
    step=n;error.textContent="";
    f.querySelector("#step").textContent=(n+1)+" / 3";
    f.querySelector("h2").textContent=[tr("Biznesingiz haqida","О вашем бизнесе"),tr("Fayllarni qoʻshing","Добавьте документы"),tr("Agentlarni tanlang","Выберите агентов")][n];
    pages.forEach((div,i)=>div.hidden=i!==n);
    f.querySelector("#back").hidden=n===0||created;
    f.querySelector("#skip").hidden=n===0&&!window.workspace.businesses.some(b=>b.slug);
    f.querySelector("#next").textContent=n===2?tr("Ishni boshlash","Начать работу"):tr("Davom etish","Далее");
  };
  const busy=val=>f.querySelectorAll("button").forEach(b=>b.disabled=val);
  const home=()=>location.assign("/index.html?live");
  async function advance(skip){
    error.textContent="";busy(true);
    try{
      if(step===0 && skip){await post("onboarding/skip");return home()}
      if(step===1)files=skip?[]:Array.from(f.elements.files.files);
      if(step<2)return show(step+1);
      if(!created){
        const fd=new FormData(f);
        const body=Object.fromEntries(fd);
        delete body.files;
        body.agents=skip?agentLabels.map(a=>a[0]):fd.getAll("agents");
        await post("onboarding",body);
        created=true;show(2);
      }else if(skip)return home();
      while(files.length){
        const data=new FormData();data.set("file",files[0]);data.set("access_roles","owner");
        error.textContent=tr("Yuklanmoqda","Загрузка")+" · "+files[0].name;
        await window.KlyraAPI.archiveUpload(data);
        files.shift();
      }
      home();
    }catch(e){error.textContent=(created?tr("Biznes saqlandi. Faylni keyin arxivga qoʻshishingiz mumkin. ","Бизнес сохранён. Файл можно добавить позже. "):"")+e.message}
    finally{busy(false)}
  }
  f.onsubmit=e=>{e.preventDefault();advance(false)};
  f.querySelector("#back").onclick=()=>show(step-1);
  f.querySelector("#skip").onclick=()=>advance(true);
  show(0);
}
