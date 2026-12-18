"""Scripts used to detect login forms and fill them after explicit user approval."""
import json


LOGIN_FORM_PROBE_SCRIPT = r"""(() => {
    const visible = (input) => {
        const rect = input.getBoundingClientRect();
        const style = window.getComputedStyle(input);
        return rect.width > 0 && rect.height > 0 &&
            style.visibility !== "hidden" && style.display !== "none" &&
            !input.disabled && !input.readOnly;
    };
    return Array.from(document.querySelectorAll('input[type="password"]'))
        .some(visible);
})()"""


def build_fill_script(username, password, expected_origin):
    username_json = json.dumps(username, ensure_ascii=True)
    password_json = json.dumps(password, ensure_ascii=True)
    origin_json = json.dumps(expected_origin, ensure_ascii=True)
    return f"""(() => {{
    if (window.location.origin !== {origin_json}) return false;
    const visible = (input) => {{
        const rect = input.getBoundingClientRect();
        const style = window.getComputedStyle(input);
        return rect.width > 0 && rect.height > 0 &&
            style.visibility !== "hidden" && style.display !== "none" &&
            !input.disabled && !input.readOnly;
    }};
    const passwordInput = Array.from(
        document.querySelectorAll('input[type="password"]')
    ).find(visible);
    if (!passwordInput) return false;
    const form = passwordInput.form;
    const candidates = Array.from(
        (form || document).querySelectorAll(
            'input:not([type]), input[type="text"], input[type="email"]'
        )
    ).filter(visible);
    const usernameInput =
        candidates.find((input) => input.autocomplete === "username") ||
        candidates.find((input) => input.type === "email") ||
        candidates[0];
    const setValue = (input, value) => {{
        const setter = Object.getOwnPropertyDescriptor(
            HTMLInputElement.prototype, "value"
        ).set;
        setter.call(input, value);
        input.dispatchEvent(new Event("input", {{ bubbles: true }}));
        input.dispatchEvent(new Event("change", {{ bubbles: true }}));
    }};
    if (usernameInput) setValue(usernameInput, {username_json});
    setValue(passwordInput, {password_json});
    passwordInput.focus({{ preventScroll: true }});
    return true;
}})()"""
