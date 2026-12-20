p=open('page.html').read(); s=open('app.js').read()
p=p.replace('%%DELAUNATOR%%','/* Delaunator 5.1.0 (c) Mapbox, ISC License, https://github.com/mapbox/delaunator */\n'+open('delaunator.js').read().strip()).replace('%%CORE%%',open('core.js').read()).replace('%%CAT%%',open('propcat.min.json').read().strip()).replace('%%APP%%',open('gameassets.js').read()+'\n'+open('troopkinds.js').read()+'\n'+open('builtinai.js').read()+'\n'+s+'\n'+open('triggerdefs.js').read()+'\n'+open('triggers.js').read()+'\ninitTriggers();\n').replace('%%V3D%%',open('view3d.js').read())
open('bersia-map-forge.html','w').write(p)
open('test.html','w').write('<!doctype html><html><head><meta charset=utf8><meta name=viewport content="width=device-width,initial-scale=1"></head><body>'+p+'</body></html>')

open('Bersia_Map_Forge.html','w').write('<!doctype html>\n<html lang="en">\n<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><style>body{margin:0;font:14px system-ui,sans-serif}img{max-width:100%}[hidden]{display:none!important}</style></head>\n<body>\n'+p+'\n</body>\n</html>\n')
