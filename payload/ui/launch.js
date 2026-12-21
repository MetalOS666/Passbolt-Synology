'use strict';
const form=document.querySelector('form');
const fr=navigator.language.startsWith('fr');
if(!fr){
  document.documentElement.lang='en';
  document.querySelector('label').textContent='Passbolt HTTPS address';
  document.querySelector('button').textContent='Open email server settings';
  document.querySelector('p').textContent='Sign in as a Passbolt administrator. Enter the address of your password manager.';
}
function openSettings(value){
  if(!/^https:\/\/[a-z0-9.-]+(?::[0-9]{1,5})?\/?$/i.test(value))return false;
  try{
    const url=new URL(value);
    if(url.protocol!=='https:'||!url.hostname)return false;
    location.replace(url.origin+'/app/administration/smtp-settings');
    return true;
  }catch{return false;}
}
form.onsubmit=e=>{
  e.preventDefault();
  if(!openSettings(form.elements.site.value.trim())){
    form.elements.site.setCustomValidity(fr?'Adresse HTTPS invalide':'Invalid HTTPS address');
    form.reportValidity();
  }
};
form.elements.site.oninput=()=>form.elements.site.setCustomValidity('');
fetch('./site.json',{cache:'no-store',credentials:'same-origin',redirect:'error'})
  .then(r=>r.ok?r.json():null).then(site=>{if(!form.elements.site.value)openSettings(site)}).catch(()=>{});
