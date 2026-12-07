const fs = require('fs');
const path = require('path');
const { layoutProcess } = require('bpmn-auto-layout');
const dir = path.resolve('../../sprint2/bpmn');
(async () => {
  const files = fs.readdirSync(dir).filter(f => f.endsWith('_flat.bpmn'));
  for (const f of files) {
    const xml = fs.readFileSync(path.join(dir, f), 'utf8');
    const out = await layoutProcess(xml);
    const name = f.replace('_flat.bpmn', '_layout.bpmn');
    fs.writeFileSync(path.join(dir, name), out);
    console.log('laid out', name);
  }
})();
