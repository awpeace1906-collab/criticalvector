// build-feed.js
// Writes feed.xml (RSS 2.0) from posts.json: the 30 newest entries.
// Called by build-post-lists.js, so it refreshes on every push to main.

const fs   = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..');
const SITE = 'https://www.thecriticalvector.com';
const MAX  = 30;

const ENTITIES = { '&': '&amp;', '<': '&lt;', '>': '&gt;' };
// Titles may already hold entities such as &amp;, so only bare characters are escaped.
const esc = s => String(s).replace(/&(?!(?:amp|lt|gt|#\d+|#x[\da-f]+);)|[<>]/gi, c => ENTITIES[c]);

function buildFeed(posts) {
  const items = posts.slice(0, MAX).map(p => {
    const url = `${SITE}/${p.file}`;
    return `    <item>
      <title>${esc(p.title)}</title>
      <link>${url}</link>
      <guid>${url}</guid>
      <pubDate>${new Date(p.date).toUTCString()}</pubDate>
      <category>${esc(p.type)}</category>
    </item>`;
  }).join('\n');

  fs.writeFileSync(path.join(ROOT, 'feed.xml'), `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>The Critical Vector</title>
    <link>${SITE}/</link>
    <description>Resuscitation medicine, read closely.</description>
    <language>en-us</language>
    <atom:link href="${SITE}/feed.xml" rel="self" type="application/rss+xml" />
${items}
  </channel>
</rss>
`, 'utf8');
  console.log(`Updated feed.xml (${Math.min(posts.length, MAX)} items)`);
}

module.exports = { buildFeed };
