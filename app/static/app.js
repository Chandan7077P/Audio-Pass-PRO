const $=id=>document.getElementById(id);
let selectedFile=null, operation="normalize";
const fileInput=$("file"), drop=$("drop"), processBtn=$("process");
const opButtons=[...document.querySelectorAll(".op")];
function formatSize(n){return n<1024*1024?(n/1024).toFixed(0)+" KB":(n/1024/1024).toFixed(1)+" MB"}
function chooseFile(f){if(!f)return;selectedFile=f;$("fileName").textContent=f.name;$("fileSize").textContent=formatSize(f.size);$("fileCard").classList.remove("hidden");processBtn.disabled=false;$("message").textContent="Ready to process.";$("result").classList.add("hidden")}
fileInput.addEventListener("change",e=>chooseFile(e.target.files[0]));
$("remove").onclick=()=>{selectedFile=null;fileInput.value="";$("fileCard").classList.add("hidden");processBtn.disabled=true;$("message").textContent="Choose a file to get started."};
["dragenter","dragover"].forEach(n=>drop.addEventListener(n,e=>{e.preventDefault();drop.classList.add("drag")}));
["dragleave","drop"].forEach(n=>drop.addEventListener(n,e=>{e.preventDefault();drop.classList.remove("drag")}));
drop.addEventListener("drop",e=>chooseFile(e.dataTransfer.files[0]));
function selectOperation(op){operation=op;opButtons.forEach(b=>b.classList.toggle("active",b.dataset.op===op));["lufsSetting","chunkSetting","pitchSetting","tempoSetting"].forEach(id=>$(id).classList.add("hidden"));if(op==="normalize")$("lufsSetting").classList.remove("hidden");if(op==="chunk")$("chunkSetting").classList.remove("hidden");if(op==="pitch")$("pitchSetting").classList.remove("hidden");if(op==="tempo")$("tempoSetting").classList.remove("hidden");$("formatSetting").classList.toggle("hidden",op==="chunk");$("result").classList.add("hidden")}
opButtons.forEach(b=>b.onclick=()=>selectOperation(b.dataset.op));
$("lufs").oninput=e=>$("lufsValue").textContent=e.target.value+" LUFS";
$("pitch").oninput=e=>$("pitchValue").textContent=(e.target.value>0?"+":"")+e.target.value+" semitones";
$("tempo").oninput=e=>$("tempoValue").textContent=Number(e.target.value).toFixed(2)+"×";
processBtn.onclick=async()=>{
 if(!selectedFile)return;
 processBtn.disabled=true;$("message").textContent="Processing on the audio server…";$("progress").classList.remove("hidden");$("result").classList.add("hidden");
 const data=new FormData();data.append("file",selectedFile);data.append("operation",operation);data.append("output_format",$("format").value);data.append("target_lufs",$("lufs").value);data.append("pitch_semitones",$("pitch").value);data.append("tempo",$("tempo").value);data.append("chunk_seconds",$("chunkSeconds").value);
 try{
  const response=await fetch("/api/process",{method:"POST",body:data});
  if(!response.ok){let msg="Processing failed.";try{const j=await response.json();msg=j.detail||msg}catch{}throw new Error(msg)}
  const blob=await response.blob();const url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download=operation==="chunk"?"audio-chunks.zip":`audio-pass-${operation}.${$("format").value}`;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),60000);
  $("result").classList.remove("hidden");$("message").textContent="Done — download started.";
 }catch(err){$("message").textContent=err.message;alert(err.message)}
 finally{$("progress").classList.add("hidden");processBtn.disabled=!selectedFile}
};
