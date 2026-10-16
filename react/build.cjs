const esbuild = require('esbuild');
const fs = require('node:fs');
const path = require('node:path');

const crypto = require('node:crypto');

// Tornado serves assets requested with ?v= for ten years, so the token must change with the bundle.
const stampIndex = {
  name: 'stamp-index',
  setup(build) {
    build.onEnd(() => {
      const hash = crypto.createHash('sha256');
      for (const file of ['build/static/app.js', 'build/static/app.css']) {
        if (fs.existsSync(file)) hash.update(fs.readFileSync(file));
      }
      const html = fs.readFileSync('public/index.html', 'utf8')
        .replace(/\?v=[\w-]+/g, '?v=' + hash.digest('hex').slice(0, 12));
      fs.writeFileSync('build/index.html', html);
    });
  },
};

async function main() {
  fs.mkdirSync('build/static', { recursive: true });
  fs.copyFileSync('public/index.html', 'build/index.html');
  fs.cpSync('node_modules/fancygrid/client/modules', 'build/static/modules', { recursive: true });
  const options = {
    entryPoints: ['src/index.js'], bundle: true, outfile: 'build/static/app.js',
    loader: { '.js': 'jsx', '.svg': 'file', '.png': 'file', '.gif': 'file', '.woff': 'file', '.ttf': 'file' },
    define: { 'process.env.NODE_ENV': '"production"' }, minify: true, plugins: [stampIndex],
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
