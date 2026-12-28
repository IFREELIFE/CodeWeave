// Use an explicitly trusted TypeScript compiler against an in-memory allowlist.
import {createRequire} from 'node:module'
import {resolve, relative, isAbsolute, extname} from 'node:path'
import {realpathSync, readFileSync, lstatSync} from 'node:fs'
const [compiler, rootArg, entry, symbol, ...files] = process.argv.slice(2)
if (!compiler || !isAbsolute(compiler) || !entry || !symbol || files.length > 99) throw Error('arguments')
const ts = createRequire(import.meta.url)(compiler)
const root = realpathSync(rootArg)
const sources = new Map()
const id = p => resolve(p).replaceAll('\\', '/')
for (const name of [entry,...files]) {
  if (isAbsolute(name) || name.includes(':') || name.split(/[\\/]/).some(s=>s.startsWith('.')) ||
      !['.ts', '.tsx', '.js', '.jsx'].includes(extname(name))) throw Error('file')
  const path = resolve(root, name)
  const info = lstatSync(path)
  if (realpathSync(path) !== path || !info.isFile() || info.nlink !== 1 || info.size > 524288) throw Error('link or size')
  sources.set(id(path), readFileSync(path, 'utf8'))
}
const opts = {module:ts.ModuleKind.ESNext, moduleResolution:ts.ModuleResolutionKind.Bundler,
  noEmit:true, noLib:true, allowJs:true, checkJs:true, jsx:ts.JsxEmit.Preserve, types:[], target:ts.ScriptTarget.ESNext}
const host = {
  fileExists:p=>sources.has(id(p)), readFile:p=>sources.get(id(p)),
  getSourceFile:(p,t)=>sources.has(id(p)) ? ts.createSourceFile(id(p),sources.get(id(p)),t,true) : undefined,
  getCanonicalFileName:p=>p, getCurrentDirectory:()=>id(root), useCaseSensitiveFileNames:()=>true,
  getDefaultLibFileName:()=>'', getNewLine:()=>'\n', writeFile:()=>{throw Error('read only')}
}
const program = ts.createProgram([...sources.keys()],opts,host)
const check = program.getTypeChecker()
const source = program.getSourceFile(id(resolve(root,entry)))
const mod = check.getSymbolAtLocation(source)
const unwrap = s => s && s.flags & ts.SymbolFlags.Alias ? check.getAliasedSymbol(s) : s
const selected = mod && unwrap(check.getExportsOfModule(mod).find(s=>s.name===symbol))
if (!selected?.declarations?.length) throw Error('missing export')
const calls = [], gaps = []
for (const file of program.getSourceFiles()) {
  const name = relative(root,file.fileName).replaceAll('\\','/')
  function visit(n) {
    if (ts.isCallExpression(n) && unwrap(check.getSymbolAtLocation(n.expression))===selected) {
      const where = file.getLineAndCharacterOfPosition(n.getStart(file))
      calls.push([name,where.line+1,where.character+1])
    }
    ts.forEachChild(n,visit)
  }
  visit(file)
  for (const d of [...program.getSyntacticDiagnostics(file),
                   ...program.getSemanticDiagnostics(file).filter(d=>[2305,2307,2792,2459].includes(d.code))]) {
    gaps.push([name,d.code])
  }
}
console.log(JSON.stringify({calls,gaps,scope:'selected files, direct calls only'}))
if (gaps.length) process.exitCode=1
