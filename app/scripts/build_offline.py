from pathlib import Path
import base64,json,re,gzip

ROOT=Path('/mnt/agents/output/app')
DIST=ROOT/'dist'
OUT=Path('/mnt/agents/output/SGB气流动态演示台_离线单文件.html')
html=(DIST/'index.html').read_text('utf-8')
poster='data:image/png;base64,'+base64.b64encode((DIST/'poster.png').read_bytes()).decode('ascii')
html=html.replace('./poster.png',poster)
model_b64=base64.b64encode(gzip.compress((DIST/'model.glb').read_bytes(),compresslevel=9)).decode('ascii')
manifest=json.loads((DIST/'manifest.json').read_text('utf-8'))
script_path=re.search(r'<script type="module"[^>]*src="([^"]+)"',html).group(1)
bundle=(DIST/script_path).read_text('utf-8').replace('</script','<\\/script')
worker_path=next((DIST/'assets').glob('gif.worker-*.js'))
worker=worker_path.read_text('utf-8')
payload={
 'manifest':manifest,
 'modelUrl':"__MODEL_URL__",
 'worker':worker,
}
payload_js=json.dumps(payload,ensure_ascii=False).replace('"__MODEL_URL__"',"(async function(){const b=Uint8Array.from(atob('"+model_b64+"'),c=>c.charCodeAt(0));const stream=new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'));const data=await new Response(stream).arrayBuffer();return URL.createObjectURL(new Blob([data],{type:'model/gltf-binary'}));})()")
offline_script='<script>window.__SGB_OFFLINE__='+payload_js+';</script>'
replacement=offline_script+'<script type="module">'+bundle+'</script>'
html=re.sub(r'<script type="module"[^>]*src="[^"]+"[^>]*></script>',lambda _match:replacement,html,count=1)
html='<!-- 离线单文件版：下载后直接双击打开。模型、气流路径和GIF Worker均已内嵌。 -->\n'+html
OUT.write_text(html,'utf-8')
print(OUT,OUT.stat().st_size)
