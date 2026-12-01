export default function newsletterChoice() {
    document.querySelectorAll('[data-newsletter-choice]').forEach((choice) => {
        const tabs = [...choice.querySelectorAll('[data-newsletter-tab]')];
        const panels = [...choice.querySelectorAll('[data-newsletter-panel]')];
        if (!tabs.length || !panels.length) return;

        choice.classList.add('is-enhanced');

        const selectLanguage = (language, moveFocus = false) => {
            tabs.forEach((tab) => {
                const selected = tab.dataset.newsletterTab === language;
                tab.classList.toggle('is-active', selected);
                tab.setAttribute('aria-selected', selected.toString());
                tab.tabIndex = selected ? 0 : -1;
                if (selected && moveFocus) tab.focus();
            });
            panels.forEach((panel) => {
                const selected = panel.dataset.newsletterPanel === language;
                panel.classList.toggle('is-active', selected);
                panel.hidden = !selected;
            });
        };

        tabs.forEach((tab, index) => {
            const panel = panels.find((item) => item.dataset.newsletterPanel === tab.dataset.newsletterTab);
            const tabId = `newsletter-tab-${tab.dataset.newsletterTab}`;
            const panelId = `newsletter-panel-${tab.dataset.newsletterTab}`;
            tab.id = tabId;
            tab.setAttribute('aria-controls', panelId);
            if (panel) {
                panel.id = panelId;
                panel.setAttribute('role', 'tabpanel');
                panel.setAttribute('aria-labelledby', tabId);
            }

            tab.addEventListener('click', () => selectLanguage(tab.dataset.newsletterTab));
            tab.addEventListener('keydown', (event) => {
                if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
                event.preventDefault();
                if (event.key === 'Home') {
                    selectLanguage(tabs[0].dataset.newsletterTab, true);
                    return;
                }
                if (event.key === 'End') {
                    selectLanguage(tabs[tabs.length - 1].dataset.newsletterTab, true);
                    return;
                }
                const offset = event.key === 'ArrowRight' ? 1 : -1;
                const next = tabs[(index + offset + tabs.length) % tabs.length];
                selectLanguage(next.dataset.newsletterTab, true);
            });
        });

        selectLanguage(tabs.find((tab) => tab.classList.contains('is-active'))?.dataset.newsletterTab || tabs[0].dataset.newsletterTab);
    });
}
