const assert = require('assert');
for(const kind of ['install']) for(const suffix of ['','_fre','_enu']){
 const pages=JSON.parse(require('fs').readFileSync('WIZARD_UIFILES/'+kind+'_uifile'+suffix));
 const steps=pages.map((p,i)=>({headline:p.step_title,itemId:String(i),nextId:String(i+1)}));
 const current=steps[0];
 current.owner={customuiIds:steps.map(s=>s.itemId),getStep:i=>steps[i]};
 assert.strictEqual(pages[0].items[0].subitems[0].defaultValue,suffix==='_fre');
 for(const en of [true,false,true]){
   current.getComponent=k=>({checked:k==='wizard_lang_en' && en});
   Function(pages[0].deactivate_v2)(current);
   let i=current.nextId,route=[];
   while(i!=='applyStep' && route.length<7){route.push(steps[i].headline);i=steps[i].nextId;}
   if(kind==="install") assert.strictEqual(route.pop(),"SMTP");
   assert.deepStrictEqual(route,en?['HTTPS access','MariaDB 10','Administrator']:['Accès HTTPS','MariaDB 10','Administrateur']);
 }
}
console.log('OK navigation FR/EN');
