const filter = document.querySelector('#filter');
const links = Array.from(document.querySelectorAll('nav a'));
const panels = Array.from(document.querySelectorAll('article section'));
function selectFixture() {
    const query = filter.value.trim().toLowerCase();
    for (const link of links) {
        link.hidden = !(link.textContent + ' ' + link.dataset.id).toLowerCase().includes(query);
    }
    const visible = links.filter(link => !link.hidden);
    const selected = visible.find(link => link.hash === location.hash) || visible[0];
    for (const link of links) {
        if (link === selected) link.setAttribute('aria-current', 'page');
        else link.removeAttribute('aria-current');
    }
    for (const panel of panels) panel.hidden = !selected || '#' + panel.id !== selected.hash;
    document.querySelector('#empty').hidden = visible.length > 0;
}
filter.addEventListener('input', selectFixture);
window.addEventListener('hashchange', selectFixture);
selectFixture();
