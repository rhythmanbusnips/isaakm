// This theme is mounted only in the local showcase realm. Keycloak owns every credential field.
document.addEventListener('DOMContentLoaded', async () => {
  if (location.origin !== 'http://localhost:28180') return
  const ru = document.documentElement.lang.startsWith('ru')
  const text = (en, russian) => ru ? russian : en
  const wrapper = document.getElementById('kc-header-wrapper')
  const logo = document.createElement('a')
  logo.href = 'http://localhost:28081/'
  logo.textContent = 'Esep'
  logo.setAttribute('aria-label', text('Esep home', 'На главную Esep'))
  wrapper?.replaceChildren(logo)
  const title = document.getElementById('kc-page-title')
  const message = (text, tag = 'p') => {
    const node = document.createElement(tag)
    node.textContent = text
    return node
  }
  const slogan = message(text('Your money,', 'Ваши деньги'), 'div')
  slogan.className = 'esep-heading'
  slogan.append(message(text('in balance.', 'под контролем.'), 'span'))
  wrapper?.after(slogan)
  const registration = document.getElementById('kc-register-form')
  const login = document.getElementById('kc-form-login')
  const hex = bytes => Array.from(bytes, b => b.toString(16).padStart(2, '0')).join('')
  if (login) title?.after(message(text('Sign in to manage your accounts.', 'Войдите, чтобы управлять счетами.')))
  if (registration) {
    document.title = text('Esep | Create account', 'Esep | Регистрация')
    title?.after(message(text('Choose a username without @. Enter a separate test email below.',
      'Придумайте логин без @. Для почты есть отдельное поле ниже.')))
    const username = registration.querySelector('#username')
    const email = registration.querySelector('#email')
    const submit = registration.querySelector('[type="submit"]')
    const note = message(text('Your confirmation link will arrive in the built-in test inbox. Use test details only. No external email is sent.',
      'Подтверждение придёт во встроенный тестовый ящик. Используйте вымышленные данные. На внешнюю почту письма не отправляются.'))
    note.className = 'esep-note'
    document.getElementById('kc-form-buttons').before(note)
    if (!username || !email || !submit) return
    username.autocomplete = 'username'
    username.required = true
    username.placeholder = 'dana'
    email.type = 'email'
    email.autocomplete = 'email'
    email.required = true
    email.placeholder = 'dana@example.invalid'
    const validate = () => {
      username.setCustomValidity(/[@\s]/.test(username.value)
        ? text('Enter a username without @ or spaces. Enter your email in the Email field.',
          'Введите логин без @ и пробелов. Почту укажите в поле «Электронная почта».') : '')
      email.setCustomValidity(/@(?:demo\.esep\.invalid|esep\.internal)$/i.test(email.value)
        ? text('This domain is reserved. Use a test email such as dana@example.invalid.',
          'Этот домен зарезервирован. Укажите тестовый адрес, например dana@example.invalid.') : '')
    }
    registration.addEventListener('input', validate)
    registration.addEventListener('submit', event => {
      validate()
      if (!registration.reportValidity()) event.preventDefault()
    })
    validate()
    submit.disabled = false
  }
  if (document.body.dataset.pageId === 'login-login-verify-email' ||
      document.body.dataset.pageId === 'login-verify-email') {
    document.title = text('Esep | Verify email', 'Esep | Подтверждение почты')
    const button = message(text('Verify demo email', 'Подтвердить тестовую почту'), 'button')
    button.className = 'esep-verify'
    button.type = 'button'
    const status = message('')
    status.setAttribute('role', 'status')
    document.querySelector('main .instruction')?.after(button, status)
    button.addEventListener('click', async () => {
      button.disabled = true
      try {
        // Do not put a mailbox secret in the user's email or send the session ID.
        const inbox = document.querySelector('#esep-inbox')?.dataset
        if (!inbox?.session || !inbox.tab) throw Error()
        const binding = new TextEncoder().encode(inbox.session + ':' + inbox.tab)
        const proof = hex(new Uint8Array(await crypto.subtle.digest('SHA-256', binding)))
        const res = await fetch('http://localhost:28081/_demo/verification', {
          method: 'POST', body: proof, credentials: 'omit', referrerPolicy: 'no-referrer',
          cache: 'no-store', signal: AbortSignal.timeout(8000)
        })
        if (res.status !== 200) throw Error()
        const url = new URL(await res.text())
        if (url.origin !== location.origin || url.pathname !== '/realms/esep/login-actions/action-token') throw Error()
        location.replace(url.href)
      } catch {
        status.textContent = text('No link is available in this tab. Request another email, then try again.', 'Ссылка пока недоступна. Запросите письмо ещё раз в этой вкладке.')
        button.disabled = false
      }
    })
  }
})
