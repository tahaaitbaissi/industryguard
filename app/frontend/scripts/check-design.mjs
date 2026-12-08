import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const projectRoot = fileURLToPath(new URL('..', import.meta.url));
const sourceRoot = join(projectRoot, 'src');
const allowedTokensImport = '../../../docs/design-system/tokens.css';

const rules = [
  {
    name: 'raw color',
    pattern: /#[0-9a-fA-F]{3,8}\b|\brgba?\s*\(|\bhsla?\s*\(/,
    message: 'Use a semantic token from docs/design-system/tokens.css instead of a raw color.',
  },
  {
    name: 'gradient',
    pattern: /\b(?:linear|radial|conic)-gradient\s*\(/i,
    message: 'Gradients are banned by DESIGN.md.',
  },
  {
    name: 'emoji',
    pattern: /[\p{Extended_Pictographic}\u{1F1E6}-\u{1F1FF}]/u,
    message: 'Emoji are banned as UI or decoration.',
  },
  {
    name: 'placeholder copy',
    pattern: /\b(?:lorem ipsum|john doe|jane doe|acme corp|foo bar)\b/i,
    message: 'Use real domain copy; placeholder names are banned.',
  },
];

function walk(directory) {
  return readdirSync(directory).flatMap((entry) => {
    const fullPath = join(directory, entry);
    return statSync(fullPath).isDirectory() ? walk(fullPath) : [fullPath];
  });
}

const files = walk(sourceRoot).filter((file) => /\.(?:tsx?|css)$/.test(file));
const violations = [];

for (const file of files) {
  const text = readFileSync(file, 'utf8');
  const lines = text.split(/\r?\n/);

  lines.forEach((line, index) => {
    for (const rule of rules) {
      if (rule.pattern.test(line)) {
        violations.push({
          file: relative(projectRoot, file),
          line: index + 1,
          rule: rule.name,
          message: rule.message,
          snippet: line.trim(),
        });
      }
    }
  });
}

const stylesPath = join(sourceRoot, 'styles.css');
const stylesText = readFileSync(stylesPath, 'utf8');
if (!stylesText.includes(`@import "${allowedTokensImport}";`)) {
  violations.push({
    file: 'src/styles.css',
    line: 1,
    rule: 'missing token import',
    message: `styles.css must import ${allowedTokensImport}.`,
    snippet: '',
  });
}

if (violations.length > 0) {
  console.error('Design system violations:\n');
  for (const violation of violations) {
    console.error(
      `${violation.file}:${violation.line}  [${violation.rule}] ${violation.message}`,
    );
    if (violation.snippet) {
      console.error(`  ${violation.snippet}`);
    }
  }
  console.error(`\n${violations.length} violation(s). See DESIGN.md and docs/design-system/.`);
  process.exit(1);
}

console.log(`Design lint clean: ${files.length} files, semantic tokens only.`);
