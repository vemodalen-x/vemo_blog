// Toggle the menu open and close when on mobile
export default function menuOpen() {
    const burgerButton = document.querySelector('.gh-burger');
    if (!burgerButton) {
        return;
    }

    burgerButton.addEventListener('click', function () {
        document.body.classList.toggle('gh-head-open');
        burgerButton.setAttribute('aria-expanded', document.body.classList.contains('gh-head-open').toString());
    });

    document.querySelectorAll('.gh-head-menu a').forEach((link) => {
        link.addEventListener('click', () => {
            document.body.classList.remove('gh-head-open');
            burgerButton.setAttribute('aria-expanded', 'false');
        });
    });

    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape' && document.body.classList.contains('gh-head-open')) {
            document.body.classList.remove('gh-head-open');
            burgerButton.setAttribute('aria-expanded', 'false');
            burgerButton.focus();
        }
    });
}
