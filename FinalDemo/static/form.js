const form = document.querySelector('form');
const profile = document.querySelector('#profile');
const questions = document.querySelector('#questions');
function updateFields() {
    const selected = [...form.querySelectorAll(':checked[type=checkbox]')].map(box => box.value);
    for (const group of form.querySelectorAll('fieldset')) {
        const code = group.dataset.code;
        group.hidden = group.disabled = !selected.includes(code);
        const scores = group.querySelector('.scores');
        scores.hidden = form.elements[code + 'status'].value !== 'rated';
        for (const select of scores.querySelectorAll('select')) select.disabled = scores.hidden;
        form.elements[code + 'review_on'].min = form.elements.assessed_on.value;
    }
    return selected.length;
}
form.addEventListener('change', updateFields);
document.querySelector('#next').onclick = () => {
    for (const input of profile.querySelectorAll('input[required]')) {
        if (!input.reportValidity()) return;
    }
    if (!updateFields()) {
        document.querySelector('#notice').textContent = 'Select at least one asset.';
        return;
    }
    profile.hidden = true;
    questions.hidden = false;
    window.scrollTo(0,0);
};
document.querySelector('#back').onclick = () => {
    profile.hidden = false;
    questions.hidden = true;
};
form.addEventListener('submit', event => {
    if (event.submitter?.value === 'finish' && questions.hidden) event.preventDefault();
});
updateFields();
