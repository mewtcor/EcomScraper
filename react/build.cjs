const esbuild = require('esbuild');
const fs = require('node:fs');
const path = require('node:path');

async function main() {
  fs.mkdirSync('build/static', { recursive: true });
  fs.copyFileSync('public/index.html', 'build/index.html');
  fs.cpSync('node_modules/fancygrid/client/modules', 'build/static/modules', { recursive: true });
  const options = {
    entryPoints: ['src/index.js'], bundle: true, outfile: 'build/static/app.js',
    loader: { '.js': 'jsx', '.svg': 'file', '.png': 'file', '.gif': 'file', '.woff': 'file', '.ttf': 'file' },
    define: { 'process.env.NODE_ENV': '"production"' }, minify: true,
  };
  if (process.argv.includes('--watch')) {
    const context = await esbuild.context(options);
    await context.watch();
    console.log('Watching UI source. Start the Python server to open the UI.');
  } else {
    await esbuild.build(options);
    console.log('UI built.');
  }
}
main().catch(error => { console.error(error); process.exit(1); });
