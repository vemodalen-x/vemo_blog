export default function resourceFilter() {
    document.querySelectorAll('[data-resource-library]').forEach((library) => {
        const cards = [...library.querySelectorAll('[data-resource-card]')];
        const buttons = [...library.querySelectorAll('[data-filter]')];
        const search = library.querySelector('[data-resource-search]');
        const summary = library.querySelector('[data-filter-summary]');
        const noResults = library.querySelector('[data-no-results]');
        const pagination = library.querySelector('.gh-pagination');
        const isEnglish = Boolean(library.closest('[lang="en"]'));
        const requestedFilter = new URLSearchParams(window.location.search).get('topic');
        let activeFilter = buttons.some((button) => button.dataset.filter === requestedFilter)
            ? requestedFilter
            : 'all';

        const syncFilterUrl = () => {
            const url = new URL(window.location.href);
            if (activeFilter === 'all') {
                url.searchParams.delete('topic');
            } else {
                url.searchParams.set('topic', activeFilter);
            }
            window.history.replaceState({}, '', `${url.pathname}${url.search}${url.hash}`);
        };

        const applyFilters = () => {
            const query = search ? search.value.trim().toLocaleLowerCase() : '';
            let visibleCount = 0;

            cards.forEach((card) => {
                const category = card.dataset.category || '';
                const copy = card.textContent.toLocaleLowerCase();
                const categoryMatches = activeFilter === 'all' || category === activeFilter;
                const searchMatches = !query || copy.includes(query);
                const isVisible = categoryMatches && searchMatches;

                card.hidden = !isVisible;
                if (isVisible) visibleCount += 1;
            });

            if (summary) {
                summary.textContent = query || activeFilter !== 'all'
                    ? (isEnglish ? `${visibleCount} result${visibleCount === 1 ? '' : 's'} on this page` : `本页显示 ${visibleCount} 篇匹配文章`)
                    : '';
            }
            if (noResults) noResults.hidden = visibleCount !== 0;
            if (pagination) pagination.hidden = Boolean(query || activeFilter !== 'all');
        };

        buttons.forEach((button) => {
            const selected = button.dataset.filter === activeFilter;
            button.classList.toggle('is-active', selected);
            button.setAttribute('aria-pressed', selected.toString());
            button.addEventListener('click', () => {
                activeFilter = button.dataset.filter;
                buttons.forEach((item) => {
                    const selected = item === button;
                    item.classList.toggle('is-active', selected);
                    item.setAttribute('aria-pressed', selected.toString());
                });
                syncFilterUrl();
                applyFilters();
            });
        });

        if (search) search.addEventListener('input', applyFilters);
        applyFilters();
    });
}
