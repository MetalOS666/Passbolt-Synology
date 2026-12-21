const vm=require('vm'),fs=require('fs'),assert=require('assert');
const code=fs.readFileSync('payload/ui/launch.js','utf8');
(async()=>{
 for(const site of ['https://example.org:8443','http://example.org','https://user@example.com','https://example.org/path',null]){
   const form={elements:{site:{value:''}}};
   let url;
   vm.runInNewContext(code,{URL,document:{querySelector:()=>form},navigator:{language:'fr'},location:{replace:s=>url=s},fetch:async path=>{
     assert.strictEqual(path,'./site.json');return {ok:!!site,json:async()=>site};
   }});
   await new Promise(resolve=>setImmediate(resolve));
   assert.strictEqual(url,site==='https://example.org:8443'?site+'/app/administration/smtp-settings':undefined);
   form.elements.site.value='https://manual.example.org/';
   form.onsubmit({preventDefault(){}});
   assert.strictEqual(url,'https://manual.example.org/app/administration/smtp-settings');
 }
 console.log('OK automatic and manual launch');
})();
