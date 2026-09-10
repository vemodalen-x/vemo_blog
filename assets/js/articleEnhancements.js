function makeHeadingId(heading, index) {
    if (heading.id) return heading.id;
    const slug = heading.textContent
        .trim()
        .toLocaleLowerCase()
        .replace(/[^\p{Letter}\p{Number}]+/gu, '-')
        .replace(/^-|-$/g, '');
    const base = slug || `section-${index + 1}`;
    let candidate = base;
    let suffix = 2;
    while (document.getElementById(candidate)) {
        candidate = `${base}-${suffix}`;
        suffix += 1;
    }
    heading.id = candidate;
    return heading.id;
}

function addTableOfContents(content) {
    const toc = document.querySelector('[data-toc]');
    const list = toc?.querySelector('[data-toc-list]');
    const headings = [...content.querySelectorAll('h2, h3')];
    if (!toc || !list || headings.length < 2) return;

    headings.forEach((heading, index) => {
        const id = makeHeadingId(heading, index);
        const item = document.createElement('li');
        const link = document.createElement('a');
        item.classList.toggle('is-subheading', heading.tagName === 'H3');
        link.href = `#${encodeURIComponent(id)}`;
        link.dataset.target = id;
        link.textContent = heading.textContent;
        item.append(link);
        list.append(item);
    });
    toc.hidden = false;
    const details = toc.querySelector('[data-toc-details]');
    if (details) {
        const narrow = window.matchMedia('(max-width: 900px)');
        details.open = !narrow.matches;
        narrow.addEventListener('change', event => { details.open = !event.matches; });
    }

    if (!('IntersectionObserver' in window)) return;
    const links = [...list.querySelectorAll('a')];
    const observer = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
            if (!entry.isIntersecting) return;
            links.forEach((link) => link.classList.toggle('is-active', link.dataset.target === entry.target.id));
        });
    }, {rootMargin: '-15% 0px -70%'});
    headings.forEach((heading) => observer.observe(heading));
}

function addCodeCopyButtons(content) {
    const isEnglish = content.closest('[lang="en"]');
    content.querySelectorAll('pre').forEach((pre) => {
        const code = pre.querySelector('code')?.innerText || pre.innerText;
        const button = document.createElement('button');
        button.className = 'code-copy';
        button.type = 'button';
        button.textContent = isEnglish ? 'Copy' : '复制';
        button.addEventListener('click', async () => {
            try {
                await navigator.clipboard.writeText(code);
                button.textContent = isEnglish ? 'Copied' : '已复制';
                window.setTimeout(() => { button.textContent = isEnglish ? 'Copy' : '复制'; }, 1800);
            } catch {
                button.textContent = isEnglish ? 'Select manually' : '请手动选择';
            }
        });
        pre.append(button);
    });
}

export default function articleEnhancements() {
    if (document.querySelector('main > [lang="en"], main > article[lang="en"]')) {
        document.documentElement.lang = 'en';
    }
    const content = document.querySelector('[data-article-content]');
    if (!content) return;
    addTableOfContents(content);
    addCodeCopyButtons(content);
}
