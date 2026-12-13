/* Compare the two itinerary models. Both remain readable without script. */
for (const area of document.querySelectorAll('[data-yt-mode]')) {
  const menu=area.querySelector('.yt-mode-buttons');
  const buttons=[...menu.querySelectorAll('button[aria-controls]')];
  const panels=buttons.map(button=>document.getElementById(button.getAttribute('aria-controls')));
  if(buttons.length!==2||panels.some(panel=>!panel))continue;
  const select=index=>buttons.forEach((button,i)=>{
    button.setAttribute('aria-pressed',String(i===index));
    panels[i].hidden=i!==index;
  });
  buttons.forEach((button,i)=>button.addEventListener('click',()=>select(i)));
  select(0);
  menu.hidden=false;
}
