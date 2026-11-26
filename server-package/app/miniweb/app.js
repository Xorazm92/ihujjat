const tg=window.Telegram?.WebApp;tg?.ready();tg?.expand();
const $=id=>document.getElementById(id);let data,locked={},selection='',autofillPending=false;
const preview=new URLSearchParams(location.search).get('preview')==='1'&&!tg?.initData;
async function api(path,body={}){const r=await fetch('/api/'+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...body,init_data:tg?.initData||''})});const value=await r.json();if(!r.ok)throw Error(value.error||'Ulanishda xato');return value;}
function notice(text){$('notice').textContent=text;}
function show(step){$('editor').hidden=step!==1;$('reviewpanel').hidden=step!==2;$('done').hidden=step!==3;[1,2,3].forEach(i=>{const el=$('step'+i);el.classList.toggle('active',step===i);if(step===i)el.setAttribute('aria-current','step');else el.removeAttribute('aria-current');});window.scrollTo(0,0);}
function answers(){return Object.fromEntries(data.fields.map(f=>[f.id,$('field'+f.id).value]));}
function payload(){return {request_id:data.request_id,issuer_id:$('issuer').value,company_id:$('company').value,role:$('role').value,answers:answers()};}
function progress(){let filled=data.fields.filter(f=>!f.optional&&$('field'+f.id).value.trim()).length,total=data.fields.filter(f=>!f.optional).length;$('progress').textContent=`${filled} / ${total} majburiy maydon to‘ldirildi`;$('completion').value=total?Math.round(filled/total*100):100;}
function leaseLayout(){return data.template_id==='2703'||(preview&&!data.customer_paste);}
function render(){
 $('title').textContent=data.title;
 $('introtext').textContent=leaseLayout()?'Bu namuna shirkat tomonidan ko‘p qavatli uy yerto‘lasini ijaraga berish uchun.':'Tanlangan hujjatning maydonlarini to‘ldiring. Ixtiyoriy maydonlarni bo‘sh qoldirish mumkin.';
 $('companycard').hidden=data.customer_paste||!data.roles.length;
 $('pastecard').hidden=!data.customer_paste;
 const issuers=data.issuers||[];$('issuercard').hidden=!issuers.length;issuers.forEach(c=>{let o=document.createElement('option');o.value=c.id;o.textContent=c.name;$('issuer').append(o);});$('issuer').value=data.issuer_id||'';
 data.companies.forEach(c=>{let o=document.createElement('option');o.value=c.id;o.textContent=c.name+' · '+c.stir;$('company').append(o);});
 let empty=document.createElement('option');empty.value='';empty.textContent='Tarafni tanlang';$('role').append(empty);data.roles.forEach(r=>{let o=document.createElement('option');o.value=r.id;o.textContent=r.label;$('role').append(o);});
 let section;
 data.fields.forEach((f,i)=>{
  if(leaseLayout()?[0,3,10,17,24].includes(i):i===0||(data.customer_paste&&i===8)){section=document.createElement('div');section.className='card';let h=document.createElement('h3');h.textContent=(leaseLayout())?({0:'Shartnoma ma’lumotlari',3:'Ijaraga beruvchi',10:'Ijaraga oluvchi',17:'Ijara shartlari',24:'Qo‘shimcha shartlar'})[i]:(data.customer_paste?(i===0?'Buyurtmachi rekvizitlari':'Xizmat va shartnoma ma’lumotlari'):'To‘ldiriladigan maydonlar');section.append(h);$('fields').append(section);}
  let label=document.createElement('label');label.htmlFor='field'+f.id;label.textContent=f.label;
  if(f.optional){let small=document.createElement('small');small.textContent='ixtiyoriy';label.append(small);}
  let input=document.createElement(f.choices?.length?'select':'input');if(f.choices?.length){let o=document.createElement('option');o.value='';o.textContent='Tanlang';input.append(o);f.choices.forEach(choice=>{let o=document.createElement('option');o.value=choice;o.textContent=choice;input.append(o);});}input.id='field'+f.id;input.maxLength=500;input.autocomplete='off';input.required=!f.optional;if(f.digits)input.inputMode='numeric';if(leaseLayout()&&f.id==='2')input.placeholder='15.10.2026';
  let error=document.createElement('div');error.id='error'+f.id;error.className='error';input.setAttribute('aria-describedby',error.id);input.addEventListener('input',progress);label.append(input);section.append(label,error);
 });
 $('editor').hidden=false;selectIssuer();notice(preview?'Ko‘rinish sinovi. Haqiqiy ma’lumot va Word yaratish uchun botdan oching.':'');progress();
}
async function fill(){
 const company=$('company').value,role=$('role').value;$('rolewrap').hidden=!company;
 if(company&&!role){notice('Firma tarafini tanlang.');return;}
 if(Object.keys(locked).some(id=>$('field'+id).value!==locked[id])&&!confirm('Oldingi avtomatik rekvizitlarga kiritilgan o‘zgarishlar yangi tanlov bilan almashtiriladi. Davom etilsinmi?')){$('company').value=selection.split('|')[0]||'';$('role').value=selection.split('|')[1]||'';$('rolewrap').hidden=!$('company').value;return;}
 autofillPending=true;$('review').disabled=true;
 try{const result=preview?{answers:{}}:await api('autofill',{request_id:data.request_id,company_id:company,role});Object.keys(locked).forEach(id=>{$('field'+id).value='';$('field'+id).classList.remove('autofilled');});locked=result.answers;Object.entries(locked).forEach(([id,value])=>{$('field'+id).value=value;$('field'+id).classList.add('autofilled');});selection=company+'|'+role;$('fillnote').textContent=Object.keys(locked).length?Object.keys(locked).length+' ta rekvizit avtomatik kiritildi. Ularni tahrirlashingiz mumkin.':'';notice('');progress();}catch(e){notice(e.message);}finally{autofillPending=false;$('review').disabled=false;}
}


function selectIssuer(){
 const issuers=data.issuers||[],chosen=issuers.find(c=>c.id===$('issuer').value),waiting=issuers.length&&!chosen;
 $('issuerInfo').replaceChildren();$('issuerInfo').hidden=!chosen;
 if(chosen){Object.entries({name:'Firma',inn:'STIR',address:'Manzil',bank:'Bank',account:'Hisob raqami',mfo:'MFO',director:'Rahbar',phone:'Telefon'}).forEach(([key,label])=>{if(!chosen[key])return;let dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=label;dd.textContent=chosen[key];$('issuerInfo').append(dt,dd);});}
 $('fields').hidden=!!waiting;$('editorActions').hidden=!!waiting;$('pastecard').hidden=!data.customer_paste||!!waiting;
}
$('issuer').onchange=selectIssuer;

$('extract').onclick=async()=>{
 if(preview){$('extractResult').textContent='Bu ko‘rinish sinovi. Matnni ajratish uchun botdagi Maxsus bo‘limdan oching.';return;}
 const text=$('requisiteText').value;
 if(!text.trim()){$('extractResult').textContent='Avval rekvizitlar matnini joylang.';$('requisiteText').focus();return;}
 if(text.length>20000){$('extractResult').textContent='Matn 20 000 belgidan oshmasin.';return;}
 $('extract').disabled=true;$('review').disabled=true;autofillPending=true;
 $('extractResult').textContent='Rekvizitlar ajratilmoqda…';
 try{
  const r=await api('extract-requisites',{request_id:data.request_id,text});
  const entries=Object.entries(r.answers).filter(([id])=>$('field'+id));
  const conflicts=entries.filter(([id,value])=>$('field'+id).value.trim()&&$('field'+id).value!==value);
  const replace=!conflicts.length||confirm('Oldin kiritilgan '+conflicts.length+' ta maydon qiymati farq qiladi: '+conflicts.map(([id])=>data.fields.find(f=>f.id===id).label).join(', ')+'. Ularni yangi qiymatlar bilan almashtiraymi? Bekor qilsangiz faqat bo‘sh maydonlar to‘ldiriladi.');
  let applied=0,skipped=0;
  entries.forEach(([id,value])=>{const input=$('field'+id);if(input.value.trim()&&input.value!==value&&!replace){skipped++;return;}input.value=value;input.classList.add('autofilled');input.setAttribute('aria-invalid','false');$('error'+id).textContent='';applied++;});
  let message=entries.length?applied+' ta rekvizit maydonga kiritildi. Tekshirib chiqing.':'Aniq rekvizitlar topilmadi. Matndagi maydon nomlarini tekshiring yoki qo‘lda to‘ldiring.';
  if(skipped)message+=' '+skipped+' ta oldingi qiymat saqlandi.';
  if(r.missing.length)message+=' Topilmagan: '+r.missing.join(', ')+'.';
  if(r.warnings.length)message+=' '+r.warnings.join(' ');
  $('extractResult').textContent=message;progress();
 }catch(e){$('extractResult').textContent=e.message;}finally{$('extract').disabled=false;$('review').disabled=false;autofillPending=false;}
};

$('company').onchange=fill;$('role').onchange=fill;
$('review').onclick=async()=>{
 if(preview){notice('Bu ko‘rinish sinovi. Word yaratish uchun bot orqali oching.');return;}
 if(autofillPending)return;
 if((data.issuers||[]).length&&!$('issuer').value){notice('Ijrochi firmani tanlang.');$('issuer').focus();return;}
 if($('company').value&&!$('role').value){notice('Firma tarafini tanlang.');return;}
 if($('company').value&&selection!==$('company').value+'|'+$('role').value){notice('Firma rekvizitlari yuklanmadi. Firma va tarafni qayta tanlang.');return;}
 $('review').disabled=true;
 try{const result=await api('validate',payload());let first;
 if(result.errors.issuer_id){notice(result.errors.issuer_id);$('issuer').focus();return;}
 data.fields.forEach(f=>{$('error'+f.id).textContent=result.errors[f.id]||'';$('field'+f.id).setAttribute('aria-invalid',!!result.errors[f.id]);if(result.errors[f.id]&&!first)first=$('field'+f.id);});
 if(first){notice('Belgilangan maydonlarni tekshiring.');first.focus();return;}
 $('summary').replaceChildren();const chosen=(data.issuers||[]).find(c=>c.id===$('issuer').value);if(chosen){let dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent='Ijrochi firma';dd.textContent=chosen.name;$('summary').append(dt,dd);}data.fields.forEach(f=>{let dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=f.label;dd.textContent=result.answers[f.id]||'Kiritilmagan';$('summary').append(dt,dd);$('field'+f.id).value=result.answers[f.id]||'';});
 const w=result.wallet;$('price').textContent=(w.special_free?'Maxsus bo‘lim: hujjat bepul. Ucoin va bepul limit sarflanmaydi.':w.free_left-w.held_free>0?'Bu hujjat uchun bepul Word imkoniyatidan foydalaniladi.':'Bu hujjat narxi: 1 000 Ucoin. Balans: '+w.balance+' Ucoin.')+(w.special_free?'':' Haq faqat Word muvaffaqiyatli yuborilganda ayriladi.');notice('');show(2);
 }catch(e){notice(e.message);}finally{$('review').disabled=false;}
};
$('edit').onclick=()=>show(1);
$('generate').onclick=async()=>{ $('generate').disabled=true;
 try{const r=await api('submit',payload());if(r.state==='invalid'){show(1);notice('Maydonlarni yana tekshiring.');return;}show(3);notice('');$('result').textContent=r.result||'Word tayyorlanmoqda…';poll();}catch(e){notice(e.message);}finally{$('generate').disabled=false;}
};
async function poll(){try{const r=await api('status',{request_id:data.request_id});$('result').textContent=r.result||'Word tayyorlanmoqda…';if(['done','failed','unknown'].includes(r.state)){$('doneTitle').textContent=r.state==='done'?'Hujjat tayyor':'Bot chatini tekshiring';return;}setTimeout(poll,2500);}catch(e){notice(e.message+' Holatni botdagi Hujjatlarimdan tekshiring.');}}
$('close').onclick=()=>tg?.close();
async function boot(){try{if(preview){const r=await fetch('/preview-schema');if(!r.ok)throw Error('Ko‘rinish sinovi mavjud emas.');data=await r.json();}else{if(!tg?.initData)throw Error('Bu sahifani @ihujjatbot ichidagi Mini App tugmasi orqali oching.');data=await api('open',{template_id:new URLSearchParams(location.search).get('template')||'2703'});}render();}catch(e){notice(e.message);}}
boot();
