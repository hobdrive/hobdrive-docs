#!/usr/bin/env node
// Print the current Jekyll manuals. Canonical images remain WebP Q75.
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { fileURLToPath, pathToFileURL } = require('node:url');

async function main() {
  let chromium;
  try { ({ chromium } = require('playwright')); }
  catch { throw new Error('Install PDF tooling first: npm ci --prefix _tools'); }

  const languages = process.argv.slice(2);
  if (!languages.length || languages.some(lang => !['en', 'ru'].includes(lang)))
    throw new Error('Usage: node _tools/build_pdf.cjs en [ru] (normally use rake pdf)');
  const root = path.resolve(__dirname, '..');
  const site = path.join(root, '_site');
  const defaultChrome = process.platform === 'darwin'
    ? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' : null;
  const executablePath = process.env.CHROME_BIN ||
    (defaultChrome && fs.existsSync(defaultChrome) ? defaultChrome : undefined);
  if (executablePath && !fs.existsSync(executablePath))
    throw new Error(`Browser does not exist: ${executablePath}. Set CHROME_BIN to Chrome/Chromium.`);

  const stage = fs.mkdtempSync(path.join(os.tmpdir(), 'hobdrive-manuals-'));
  let browser;
  const outputs = [];
  try {
    try { browser = await chromium.launch({ headless: true, executablePath }); }
    catch (error) { throw new Error(`Cannot launch Chrome/Chromium. Set CHROME_BIN or run npx --prefix _tools playwright install chromium.\n${error.message}`); }
    for (const lang of languages) {
      const input = path.join(site, lang, 'user-manual.html');
      if (!fs.existsSync(input)) throw new Error(`Missing ${input}; run rake html first.`);
      const base = `https://hobdrive.${lang === 'ru' ? 'ru' : 'com'}/docs/`;
      const page = await browser.newPage();
      // Local HTML, styles and images are sufficient. No CDN or website is needed.
      await page.route(/^https?:/, route => route.abort());
      await page.goto(pathToFileURL(input).href, { waitUntil: 'load' });
      await page.evaluate(({ lang, logo }) => {
        document.documentElement.lang = lang;
        const article = document.querySelector('.markdown-body');
        const heading = article?.querySelector('h1[id]');
        if (!heading) throw new Error('The manual heading is missing');
        document.title = heading.textContent;
        // Replace the Jekyll navigation with a compact print masthead.
        while (heading.previousSibling) heading.previousSibling.remove();
        const brand = document.createElement('header');
        brand.className = 'pdf-brand';
        const image = document.createElement('img');
        image.src = logo; image.alt = 'HobDrive';
        brand.append(image); article.prepend(brand);
        for (const image of article.querySelectorAll('p > img')) {
          const paragraph = image.parentElement;
          if (paragraph.childElementCount !== 1 || paragraph.textContent.trim()) continue;
          const figure = document.createElement('figure');
          paragraph.replaceWith(figure); figure.append(image);
          const caption = figure.nextElementSibling;
          if (caption?.tagName === 'P' && caption.childElementCount === 1 && caption.firstElementChild.tagName === 'EM') {
            const label = document.createElement('figcaption');
            label.append(...caption.childNodes); caption.remove(); figure.append(label);
          }
        }
      }, { lang, logo: pathToFileURL(path.join(site, 'logo.webp')).href });
      await page.addStyleTag({ path: path.join(__dirname, 'manual-print.css') });
      await page.emulateMedia({ media: 'print' });
      const images = await page.evaluate(async () => {
        await document.fonts.ready;
        return Promise.all([...document.images].map(async image => {
          try { await image.decode(); }
          catch { throw new Error(`Image failed to load: ${image.src}`); }
          if (!image.naturalWidth) throw new Error(`Empty image: ${image.src}`);
          return image.src;
        }));
      });
      if (images.length < 2) throw new Error(`No manual screenshots found for ${lang}`);

      // PDF has no native WebP stream. Chrome otherwise writes the decoded
      // screenshots as large Flate streams. Use full-resolution JPEG Q95 for
      // opaque screenshots inside the PDF; preserve transparency and the logo.
      const sources = images.map(src => {
        const url = new URL(src);
        if (url.protocol !== 'file:') throw new Error(`Non-local manual image: ${src}`);
        return `data:image/webp;base64,${fs.readFileSync(fileURLToPath(url)).toString('base64')}`;
      });
      await page.evaluate(async sources => {
        for (const [index, image] of [...document.images].entries()) {
          if (image.closest('.pdf-brand')) continue;
          // Data URLs allow canvas encoding without file:// cross-origin access.
          const original = new Image(); original.src = sources[index]; await original.decode();
          const canvas = document.createElement('canvas');
          canvas.width = original.naturalWidth; canvas.height = original.naturalHeight;
          const context = canvas.getContext('2d', { willReadFrequently: true });
          context.drawImage(original, 0, 0);
          const pixels = context.getImageData(0, 0, canvas.width, canvas.height).data;
          let opaque = true;
          for (let offset = 3; offset < pixels.length; offset += 4) {
            if (pixels[offset] !== 255) { opaque = false; break; }
          }
          if (opaque) { image.src = canvas.toDataURL('image/jpeg', .95); await image.decode(); }
        }
      }, sources);

      const links = await page.locator('a[href]').evaluateAll(anchors => anchors.map(a => a.href));
      const replacements = {};
      for (const href of links) {
        const url = new URL(href);
        if (url.protocol !== 'file:') continue;
        const target = fileURLToPath(url);
        if (target === input && url.hash) continue; // Keep clickable in-PDF contents.
        const relative = path.relative(site, target);
        if (relative.startsWith('..') || path.isAbsolute(relative) || !fs.existsSync(target))
          throw new Error(`Broken local manual link: ${href}`);
        // A downloaded PDF must not link into the build computer's filesystem.
        replacements[href] = new URL(relative.split(path.sep).join('/'), base).href + url.search + url.hash;
      }
      await page.evaluate(replacements => {
        for (const a of document.querySelectorAll('a[href]')) {
          if (replacements[a.href]) a.href = replacements[a.href];
          if (a.hash && a.href.split('#')[0] === location.href.split('#')[0] &&
              !document.getElementById(decodeURIComponent(a.hash.slice(1))))
            throw new Error(`Broken contents anchor: ${a.hash}`);
        }
      }, replacements);

      const name = `user-manual-${lang}.pdf`;
      const temporary = path.join(stage, name);
      await page.pdf({
        path: temporary, format: 'A4', preferCSSPageSize: true, printBackground: true,
        tagged: true, outline: true, displayHeaderFooter: true,
        headerTemplate: '<span></span>',
        footerTemplate: `<div style="width:100%;font:8px Arial;color:#536271;text-align:center">HobDrive · ${lang.toUpperCase()} · <span class="pageNumber"></span> / <span class="totalPages"></span></div>`
      });
      const data = fs.readFileSync(temporary);
      if (data.subarray(0, 5).toString() !== '%PDF-') throw new Error(`Invalid PDF: ${name}`);
      outputs.push({ name, temporary, bytes: data.length, images: images.length });
      await page.close();
    }
    await browser.close(); browser = null;
    // Commit outputs only after every requested language rendered successfully.
    for (const output of outputs) {
      const destination = path.join(root, output.name);
      const pending = `${destination}.tmp`;
      fs.copyFileSync(output.temporary, pending); fs.renameSync(pending, destination);
      fs.copyFileSync(destination, path.join(site, output.name));
      console.log(`${output.name}: ${(output.bytes / 1e6).toFixed(2)} MB, ${output.images} verified images`);
    }
  } finally {
    if (browser) await browser.close();
    fs.rmSync(stage, { recursive: true, force: true });
  }
}

main().catch(error => { console.error(error.message); process.exitCode = 1; });
