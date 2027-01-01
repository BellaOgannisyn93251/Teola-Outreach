
/* ===== TEOLA OUTREACH ===== */


/* Названия вкладок */

const labels = {
    overview: "Обзор",
    search: "Поиск клиентов",
    filters: "Фильтры",
    messages: "Сообщения",
    analytics: "Аналитика",
    settings: "Настройки аккаунта",
    subscription: "Тариф и подписка",
    payment: "Оформление подписки"
};


/* ===== ПЕРЕКЛЮЧЕНИЕ ВКЛАДОК ===== */

function showView(name) {
    document.querySelectorAll('.view').forEach(view => {
        view.classList.remove('active');
    });

    document.querySelectorAll('.nav-item').forEach(item => {
        item.classList.toggle('active', item.dataset.view === name);
    });

    const view = document.getElementById('view-' + name);

    if (view) {
        view.classList.add('active');
    }

    const crumb = document.getElementById('crumb-current');

    if (crumb) {
        crumb.textContent = labels[name] || 'Обзор';
    }
}

document.querySelectorAll('.nav-item').forEach(button => {
    button.addEventListener('click', () => showView(button.dataset.view));
});

document.querySelectorAll('[data-go]').forEach(button => {
    button.addEventListener('click', () => showView(button.dataset.go));
});


/* ===== ОТКРЫТИЕ НАСТРОЕК АККАУНТА ===== */

const accountSettingsButton = document.getElementById('account-settings-button');

if (accountSettingsButton) {
    accountSettingsButton.addEventListener('click', () => {
        document.querySelector('.account-menu')?.removeAttribute('open');
        showView('settings');
    });
}


/* ===== ОТКРЫТИЕ ТАРИФОВ И ПОДПИСКИ ===== */

const subscriptionButton = document.getElementById('subscription-button');

if (subscriptionButton) {
    subscriptionButton.addEventListener('click', () => {
        document.querySelector('.account-menu')?.removeAttribute('open');
        showView('subscription');
    });
}


/* ===== АВТОРИЗАЦИЯ ===== */

const authScreen = document.getElementById('auth-screen');
const appShell = document.querySelector('.app-shell');

const loginForm = document.getElementById('login-form');
const registerForm = document.getElementById('register-form');

const authTitle = document.getElementById('auth-title');
const authDescription = document.getElementById('auth-description');
const authMessage = document.getElementById('auth-message');

const authSwitchText = document.getElementById('auth-switch-text');
const authSwitchButton = document.getElementById('auth-switch-button');

const authResend = document.getElementById('auth-resend');
const resendButton = document.getElementById('resend-verification');

const logoutButton = document.getElementById('logout-button');

// ===== ПОКАЗАТЬ / СКРЫТЬ ПАРОЛЬ =====

const loginPassword = document.getElementById('login-password');
const loginPasswordToggle = document.getElementById('login-password-toggle');

if (loginPassword && loginPasswordToggle) {
    const eyeOpen = loginPasswordToggle.querySelector('.eye-open');
    const eyeClosed = loginPasswordToggle.querySelector('.eye-closed');

    // Начальное состояние: пароль виден.
    loginPassword.type = 'text';

    function updatePasswordVisibility() {
        const isVisible = loginPassword.type === 'text';

        if (eyeOpen) {
            eyeOpen.style.display = isVisible ? 'inline' : 'none';
        }

        if (eyeClosed) {
            eyeClosed.style.display = isVisible ? 'none' : 'inline';
        }

        loginPasswordToggle.setAttribute(
            'aria-label',
            isVisible ? 'Скрыть пароль' : 'Показать пароль'
        );

        loginPasswordToggle.setAttribute(
            'aria-pressed',
            String(isVisible)
        );
    }

    updatePasswordVisibility();

    loginPasswordToggle.addEventListener('click', function (event) {
        event.preventDefault();

        loginPassword.type =
            loginPassword.type === 'text' ? 'password' : 'text';

        updatePasswordVisibility();
    });
}

// ===== ПЕРЕКЛЮЧАТЕЛИ ПАРОЛЕЙ РЕГИСТРАЦИИ =====

function setupRegistrationPasswordToggle(inputId, toggleId) {
    const password = document.getElementById(inputId);
    const toggle = document.getElementById(toggleId);

    if (!password || !toggle) return;

    const eyeOpen = toggle.querySelector('.eye-open');
    const eyeClosed = toggle.querySelector('.eye-closed');

    // Начальное состояние: пароль виден.
    password.type = 'text';

    function updateVisibility() {
        const isVisible = password.type === 'text';

        if (eyeOpen) {
            eyeOpen.style.display = isVisible ? 'inline' : 'none';
        }

        if (eyeClosed) {
            eyeClosed.style.display = isVisible ? 'none' : 'inline';
        }

        toggle.setAttribute(
            'aria-label',
            isVisible ? 'Скрыть пароль' : 'Показать пароль'
        );

        toggle.setAttribute(
            'aria-pressed',
            String(isVisible)
        );
    }

    updateVisibility();

    toggle.addEventListener('click', function (event) {
        event.preventDefault();

        password.type =
            password.type === 'text' ? 'password' : 'text';

        updateVisibility();
    });
}

setupRegistrationPasswordToggle(
    'register-password',
    'register-password-toggle'
);

setupRegistrationPasswordToggle(
    'register-password-repeat',
    'register-password-repeat-toggle'
);

// ===== КОНЕЦ ПЕРЕКЛЮЧАТЕЛЕЙ ПАРОЛЕЙ =====

let authMode = 'login';
let pendingVerificationEmail = '';


function showAuthMessage(message, isError = false) {
    if (!authMessage) return;

    authMessage.textContent = message;
    authMessage.classList.add('is-visible');
    authMessage.classList.toggle('is-error', isError);
}


function clearAuthMessage() {
    if (!authMessage) return;

    authMessage.textContent = '';
    authMessage.classList.remove('is-visible', 'is-error');
}


function setAuthMode(mode) {
    authMode = mode;

    clearAuthMessage();

    if (authResend) {
        authResend.hidden = true;
    }

    if (!loginForm || !registerForm || !authSwitchButton) {
        console.error('TEOLA: Не найдены элементы авторизации.');
        return;
    }

    if (mode === 'login') {
        loginForm.hidden = false;
        registerForm.hidden = true;

        if (authTitle) {
            authTitle.textContent = 'Вход в аккаунт';
        }

        if (authDescription) {
            authDescription.textContent = 'Войди, чтобы продолжить работу.';
        }

        if (authSwitchText) {
            authSwitchText.textContent = 'Нет аккаунта?';
        }

        authSwitchButton.textContent = 'Зарегистрируйся за 1 мин.';

    } else {
        loginForm.hidden = true;
        registerForm.hidden = false;

        if (authTitle) {
            authTitle.textContent = 'Создание аккаунта';
        }

        if (authDescription) {
            authDescription.textContent = 'Заполни данные для регистрации.';
        }

        if (authSwitchText) {
            authSwitchText.textContent = 'Уже есть аккаунт?';
        }

        authSwitchButton.textContent = 'Войти';
    }
}


function showAuth() {
    appShell.hidden = true;
    authScreen.hidden = false;

    setAuthMode('login');
}


function showApplication(user) {
    authScreen.hidden = true;
    appShell.hidden = false;

    const nameElement = document.querySelector('.account-name');
    const avatarElement = document.querySelector('.account-avatar');

    const firstName = user?.first_name || '';

    if (nameElement) {
        nameElement.textContent = 'Мой аккаунт';
    }

    if (avatarElement) {
        avatarElement.textContent =
            firstName.charAt(0).toUpperCase() || 'T';
    }

    // Загружаем сохранённые настройки фильтров пользователя.
    loadFilterSettings();
}


async function apiRequest(url, options = {}) {
    const response = await fetch(url, {
        credentials: 'same-origin',
        ...options,
        headers: {
            ...(options.headers || {})
        }
    });

    let data = {};

    try {
        data = await response.json();
    } catch (error) {
        data = {};
    }

    if (!response.ok) {
        const message =
            data.detail ||
            data.message ||
            'Произошла ошибка. Попробуй ещё раз.';

        const error = new Error(
            typeof message === 'string'
                ? message
                : 'Проверь введённые данные.'
        );

        error.status = response.status;
        throw error;
    }

    return data;
}


function getUserFromResponse(data) {
    return data.user || data;
}


/* Проверка текущей сессии */

async function checkAuth() {
    try {
        const data = await apiRequest('/api/auth/me');

        showApplication(getUserFromResponse(data));

    } catch (error) {
        showAuth();
    }
}


/* Переключение между входом и регистрацией */

if (authSwitchButton) {
    authSwitchButton.addEventListener('click', () => {
        setAuthMode(authMode === 'login' ? 'register' : 'login');
    });
}


/* Вход */

if (loginForm) {
    loginForm.addEventListener('submit', async event => {
        event.preventDefault();

        clearAuthMessage();

        const submitButton = loginForm.querySelector('button[type="submit"]');

        const email = document.getElementById('login-email').value.trim();
        const password = document.getElementById('login-password').value;

        submitButton.disabled = true;

        try {
            await apiRequest('/api/auth/login', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    email,
                    password
                })
            });

            const data = await apiRequest('/api/auth/me');

            showApplication(getUserFromResponse(data));

            loginForm.reset();

        } catch (error) {
            showAuthMessage(
                error.status === 403
                    ? 'Сначала подтверди почту. После этого сможешь войти.'
                    : error.message,
                true
            );
        } finally {
            submitButton.disabled = false;
        }
    });
}


/* Регистрация */

if (registerForm) {
    registerForm.addEventListener('submit', async event => {
        event.preventDefault();

        clearAuthMessage();

        const firstName =
            document.getElementById('register-first-name').value.trim();

        const lastName =
            document.getElementById('register-last-name').value.trim();

        const email =
            document.getElementById('register-email').value.trim();

        const password =
            document.getElementById('register-password').value;

        const passwordRepeat =
            document.getElementById('register-password-repeat').value;

        if (password.length < 8) {
            showAuthMessage('Пароль должен содержать минимум 8 символов.', true);
            return;
        }

        if (password !== passwordRepeat) {
            showAuthMessage('Пароли не совпадают.', true);
            return;
        }

        const submitButton =
            registerForm.querySelector('button[type="submit"]');

        submitButton.disabled = true;

        try {
            await apiRequest('/api/auth/register', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    first_name: firstName,
                    last_name: lastName,
                    email,
                    password
                })
            });

            pendingVerificationEmail = email;

            showAuthMessage(
                'Аккаунт создан. Проверь почту и перейди по ссылке из письма, чтобы подтвердить адрес.'
            );

            if (authResend) {
                authResend.hidden = false;
            }

        } catch (error) {
            showAuthMessage(error.message, true);
        } finally {
            submitButton.disabled = false;
        }
    });
}


/* Повторная отправка письма */

if (resendButton) {
    resendButton.addEventListener('click', async () => {
        if (!pendingVerificationEmail) return;

        resendButton.disabled = true;

        try {
            await apiRequest('/api/auth/resend-verification', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    email: pendingVerificationEmail
                })
            });

            showAuthMessage('Письмо отправлено ещё раз. Проверь почту.');

        } catch (error) {
            showAuthMessage(error.message, true);
        } finally {
            resendButton.disabled = false;
        }
    });
}


/* Выход */

if (logoutButton) {
    logoutButton.addEventListener('click', async () => {
        logoutButton.disabled = true;

        try {
            await apiRequest('/api/auth/logout', {
                method: 'POST'
            });

            const accountMenu = document.querySelector('.account-menu');

            if (accountMenu) {
                accountMenu.open = false;
            }

            showAuth();

        } catch (error) {
            alert('Не удалось выйти из аккаунта. Попробуй ещё раз.');
        } finally {
            logoutButton.disabled = false;
        }
    });
}


/* Проверяем авторизацию при открытии приложения */

showAuth();
checkAuth();


/* ===== ПОЛЗУНОК ЦЕЛЕВОГО КОЛИЧЕСТВА ===== */

const range = document.getElementById('target');
const output = document.getElementById('target-value');

if (range && output) {
    range.addEventListener('input', () => {
        output.value = range.value;
    });
}


/* ===== ПОЛЗУНКИ И СОХРАНЕНИЕ ФИЛЬТРОВ ===== */

const filterSliders = [
    {
        inputId: 'filter-visual-max',
        outputId: 'filter-visual-value',
        format: value => `${value}/10`
    },
    {
        inputId: 'filter-reviews-max',
        outputId: 'filter-reviews-value',
        format: value => Number(value).toLocaleString('ru-RU')
    },
    {
        inputId: 'filter-photos-max',
        outputId: 'filter-photos-value',
        format: value => value
    },
    {
        inputId: 'filter-rating-max',
        outputId: 'filter-rating-value',
        format: value =>
            `${Number(value).toFixed(1).replace('.', ',')} ★`
    }
];

filterSliders.forEach(filter => {
    const slider = document.getElementById(filter.inputId);
    const valueOutput = document.getElementById(filter.outputId);

    if (!slider || !valueOutput) return;

    const updateValue = () => {
        valueOutput.textContent = filter.format(slider.value);
    };

    slider.addEventListener('input', updateValue);
    updateValue();
});


// Кнопка сохранения фильтров.
const filterSaveButton = document.getElementById('save-filters');

let filterSaveMessage = document.getElementById('filter-save-message');

if (filterSaveButton && !filterSaveMessage) {
    filterSaveMessage = document.createElement('div');
    filterSaveMessage.id = 'filter-save-message';
    filterSaveMessage.className = 'save-message';

    filterSaveButton.insertAdjacentElement('afterend', filterSaveMessage);
}


// Все восемь элементов фильтров.
const filterControlIds = [
    'filter-visual-enabled',
    'filter-visual-max',
    'filter-reviews-enabled',
    'filter-reviews-max',
    'filter-photos-enabled',
    'filter-photos-max',
    'filter-rating-enabled',
    'filter-rating-max'
];

let filterChangeVersion = 0;


// Получение значений фильтров.
function getFilterSettings() {
    return {
        visual_enabled: document.getElementById('filter-visual-enabled').checked,
        visual_max: Number(document.getElementById('filter-visual-max').value),

        reviews_enabled: document.getElementById('filter-reviews-enabled').checked,
        reviews_max: Number(document.getElementById('filter-reviews-max').value),

        photos_enabled: document.getElementById('filter-photos-enabled').checked,
        photos_max: Number(document.getElementById('filter-photos-max').value),

        rating_enabled: document.getElementById('filter-rating-enabled').checked,
        rating_max: Number(document.getElementById('filter-rating-max').value)
    };
}


// Показ сообщения под кнопкой.
function showFilterMessage(message, isError = false) {
    if (!filterSaveMessage) return;

    filterSaveMessage.textContent = message;
    filterSaveMessage.classList.add('is-visible');
    filterSaveMessage.classList.toggle('is-error', isError);
}


// Удаление сообщения.
function clearFilterMessage() {
    if (!filterSaveMessage) return;

    filterSaveMessage.textContent = '';
    filterSaveMessage.classList.remove('is-visible', 'is-error');
}


// Применение настроек, полученных от сервера.
function applyFilterSettings(settings) {
    document.getElementById('filter-visual-enabled').checked = settings.visual_enabled;
    document.getElementById('filter-visual-max').value = settings.visual_max;

    document.getElementById('filter-reviews-enabled').checked = settings.reviews_enabled;
    document.getElementById('filter-reviews-max').value = settings.reviews_max;

    document.getElementById('filter-photos-enabled').checked = settings.photos_enabled;
    document.getElementById('filter-photos-max').value = settings.photos_max;

    document.getElementById('filter-rating-enabled').checked = settings.rating_enabled;
    document.getElementById('filter-rating-max').value = settings.rating_max;

    filterSliders.forEach(filter => {
        const slider = document.getElementById(filter.inputId);

        if (slider) {
            slider.dispatchEvent(new Event('input'));
        }
    });
}


// Загрузка настроек пользователя.
async function loadFilterSettings() {
    try {
        const settings = await apiRequest('/api/filters');

        applyFilterSettings(settings);
        clearFilterMessage();

    } catch (error) {
        console.error('Не удалось загрузить настройки фильтров:', error);
    }
}


// Скрываем подтверждение при изменении любого фильтра.
filterControlIds.forEach(id => {
    const control = document.getElementById(id);

    if (!control) return;

    const handleFilterChange = () => {
        filterChangeVersion++;
        clearFilterMessage();
    };

    control.addEventListener('input', handleFilterChange);
    control.addEventListener('change', handleFilterChange);
});


// Сохранение фильтров.
if (filterSaveButton) {
    filterSaveButton.addEventListener('click', async () => {
        if (filterSaveButton.disabled) return;

        const settings = getFilterSettings();
        const currentVersion = filterChangeVersion;

        filterSaveButton.disabled = true;
        filterSaveButton.textContent = 'Сохраняем...';

        try {
            await apiRequest('/api/filters', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(settings)
            });

            if (currentVersion === filterChangeVersion) {
                showFilterMessage('Настройки фильтров сохранены.');
            }

        } catch (error) {
            showFilterMessage(error.message || 'Не удалось сохранить настройки.', true);

        } finally {
            filterSaveButton.disabled = false;
            filterSaveButton.innerHTML = 'Сохранить изменения <span>→</span>';
        }
    });
}

/* ===== КОНЕЦ БЛОКА ФИЛЬТРОВ ===== */


/* ===== СООБЩЕНИЕ О СОХРАНЕНИИ НАСТРОЕК ===== */

const saveMessage = document.getElementById('save-message');

let saveMessageTimer = null;
let saveMessageHideTimer = null;

if (saveMessage) {
    saveMessage.style.display = 'none';
}

function showSaveMessage(text) {
    if (!saveMessage) return;

    if (saveMessageTimer !== null) {
        clearTimeout(saveMessageTimer);
    }

    if (saveMessageHideTimer !== null) {
        clearTimeout(saveMessageHideTimer);
    }

    saveMessage.textContent = text;

    saveMessage.style.display = 'block';
    saveMessage.style.marginLeft = '12px';
    saveMessage.style.marginTop = '10px';
    saveMessage.style.overflow = 'hidden';
    saveMessage.style.maxHeight = '0';
    saveMessage.style.opacity = '0';
    saveMessage.style.transform = 'translateY(-5px)';

    saveMessage.style.transition =
        'max-height .25s ease, opacity .25s ease, transform .25s ease';

    void saveMessage.offsetHeight;

    saveMessage.style.maxHeight = '60px';
    saveMessage.style.opacity = '1';
    saveMessage.style.transform = 'translateY(0)';

    saveMessageTimer = setTimeout(() => {
        saveMessage.style.maxHeight = '0';
        saveMessage.style.opacity = '0';
        saveMessage.style.transform = 'translateY(-5px)';

        saveMessageTimer = null;

        saveMessageHideTimer = setTimeout(() => {
            saveMessage.style.display = 'none';
            saveMessageHideTimer = null;
        }, 250);

    }, 3000);
}


/* ===== СОХРАНЕНИЕ НАСТРОЕК ПОИСКА ===== */

const saveSettingsButton = document.getElementById('save-settings');

if (saveSettingsButton) {
    saveSettingsButton.addEventListener('click', async () => {
        const payload = {
            marketplace: document.getElementById('marketplace').value,
            category: document.getElementById('category').value,
            daily_target: Number(range.value),
            criteria: ["Слабые карточки"]
        };

        try {
            const response = await fetch('/api/settings', {
                method: 'POST',
                credentials: 'same-origin',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(payload)
            });

            if (!response.ok) {
                throw new Error('Ошибка сохранения');
            }

            await response.json();

            showSaveMessage('Настройки сохранены.');

        } catch (error) {
            showSaveMessage(
                'Не удалось сохранить. Проверь, запущен ли сервер.'
            );
        }
    });
}


/* ===== КОПИРОВАНИЕ ТЕКСТА СООБЩЕНИЯ ===== */

function showCopyMessage(text) {
    const state = document.getElementById('copy-message-state');

    if (!state) return;

    if (showCopyMessage.timer) {
        clearTimeout(showCopyMessage.timer);
    }

    if (showCopyMessage.hideTimer) {
        clearTimeout(showCopyMessage.hideTimer);
    }

    state.textContent = text;

    state.style.display = 'block';
    state.style.marginLeft = '12px';
    state.style.marginTop = '10px';
    state.style.overflow = 'hidden';
    state.style.maxHeight = '0';
    state.style.opacity = '0';
    state.style.transform = 'translateY(-5px)';
    state.style.transition =
        'max-height .25s ease, opacity .25s ease, transform .25s ease';

    void state.offsetHeight;

    state.style.maxHeight = '60px';
    state.style.opacity = '1';
    state.style.transform = 'translateY(0)';

    showCopyMessage.timer = setTimeout(() => {
        state.style.maxHeight = '0';
        state.style.opacity = '0';
        state.style.transform = 'translateY(-5px)';

        showCopyMessage.timer = null;

        showCopyMessage.hideTimer = setTimeout(() => {
            state.style.display = 'none';
            showCopyMessage.hideTimer = null;
        }, 250);

    }, 3000);
}


const copyMessageButton = document.getElementById('copy-message');

if (copyMessageButton) {
    copyMessageButton.addEventListener('click', async () => {
        const message = document.getElementById('message').value;

        try {
            await navigator.clipboard.writeText(message);
            showCopyMessage('Текст скопирован.');
        } catch (error) {
            showCopyMessage('Не удалось скопировать текст.');
        }
    });
}


/* ===== ОТКРЫТИЕ И ЗАКРЫТИЕ ИНСТРУКЦИИ ===== */

const instructionButton = document.querySelector(
    '.workspace-dropdown .workspace-option:nth-child(2)'
);

const instructionOverlay =
    document.getElementById('instruction-overlay');

const instructionClose =
    document.getElementById('instruction-close');

if (instructionButton && instructionOverlay && instructionClose) {

    instructionButton.addEventListener('click', () => {
        instructionOverlay.classList.add('is-visible');
    });

    instructionClose.addEventListener('click', () => {
        instructionOverlay.classList.remove('is-visible');
    });

    instructionOverlay.addEventListener('click', event => {
        if (event.target === instructionOverlay) {
            instructionOverlay.classList.remove('is-visible');
        }
    });

    document.addEventListener('keydown', event => {
        if (event.key === 'Escape') {
            instructionOverlay.classList.remove('is-visible');
        }
    });
}


/* ===== ОТКРЫТИЕ И ЗАКРЫТИЕ О ВЕБ-ПРИЛОЖЕНИИ ===== */

const aboutButton = document.getElementById('about-button');
const aboutOverlay = document.getElementById('about-overlay');
const aboutClose = document.getElementById('about-close');

if (aboutButton && aboutOverlay && aboutClose) {

    aboutButton.addEventListener('click', () => {
        aboutOverlay.classList.add('is-visible');
    });

    aboutClose.addEventListener('click', () => {
        aboutOverlay.classList.remove('is-visible');
    });

    aboutOverlay.addEventListener('click', event => {
        if (event.target === aboutOverlay) {
            aboutOverlay.classList.remove('is-visible');
        }
    });

    document.addEventListener('keydown', event => {
        if (event.key === 'Escape') {
            aboutOverlay.classList.remove('is-visible');
        }
    });
}


/* ===== TEOLA: ПРОФИЛЬ ПОЛЬЗОВАТЕЛЯ ===== */

(() => {
    const getElement = (id) => document.getElementById(id);

    const profileButton = getElement("profile-button");
    const profileForm = getElement("profile-form");

    if (!profileButton || !profileForm) return;

    const saveButton = getElement("profile-save-button");
    const saveMessage = getElement("profile-save-message");

    function showProfileMessage(message, type = "") {
        if (!saveMessage) return;

        saveMessage.textContent = message;
        saveMessage.className = "save-message";

        if (type) {
            saveMessage.classList.add(`is-${type}`);
        }
    }

    function renderProfile(user) {
        const firstName = user.first_name || "";
        const lastName = user.last_name || "";
        const fullName = `${firstName} ${lastName}`.trim();

        getElement("profile-avatar").textContent =
            firstName.charAt(0).toLocaleUpperCase("ru-RU") || "T";

        getElement("profile-display-name").textContent =
            fullName || "Мой аккаунт";

        getElement("profile-email").textContent =
            user.email || "—";

        getElement("profile-first-name").value = firstName;
        getElement("profile-last-name").value = lastName;

        const emailStatus = getElement("profile-email-status");
        const verified = Boolean(user.email_verified);

        emailStatus.textContent = verified
            ? "Почта подтверждена"
            : "Почта не подтверждена";

        emailStatus.classList.toggle("is-verified", verified);
        emailStatus.classList.toggle("is-unverified", !verified);

        const createdAt = user.created_at
            ? new Date(user.created_at)
            : null;

        getElement("profile-created-at").textContent =
            createdAt && !Number.isNaN(createdAt.getTime())
                ? createdAt.toLocaleDateString("ru-RU", {
                    day: "numeric",
                    month: "long",
                    year: "numeric"
                })
                : "—";

        // Обновляем имя и аватар в верхнем меню.
        const accountName = document.querySelector(".account-name");
        const accountAvatar = document.querySelector(".account-avatar");

        if (accountName) {
            accountName.textContent = fullName || "Мой аккаунт";
        }

        if (accountAvatar) {
            accountAvatar.textContent =
                firstName.charAt(0).toLocaleUpperCase("ru-RU") || "T";
        }
    }

    async function loadProfile() {
        showProfileMessage("Загружаем данные...");

        try {
            const response = await fetch("/api/auth/me", {
                method: "GET",
                credentials: "same-origin"
            });

            if (!response.ok) {
                throw new Error("Не удалось загрузить профиль.");
            }

            const data = await response.json();
            const user = data.user || data;

            renderProfile(user);
            showProfileMessage("");

        } catch (error) {
            showProfileMessage(error.message, "error");
        }
    }

    // Открытие страницы профиля.
    profileButton.addEventListener("click", async () => {
        document.querySelector(".account-menu")?.removeAttribute("open");

        document.querySelectorAll(".view").forEach((view) => {
            view.classList.remove("active");
        });

        getElement("view-profile").classList.add("active");

        document.querySelectorAll(".nav-item").forEach((button) => {
            button.classList.remove("active");
        });

        const crumb = getElement("crumb-current");

        if (crumb) {
            crumb.textContent = "Профиль";
        }

        await loadProfile();
    });

    // Сохранение изменений.
    profileForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        const firstName = getElement("profile-first-name").value.trim();
        const lastName = getElement("profile-last-name").value.trim();

        if (!firstName) {
            showProfileMessage("Укажи имя.", "error");
            return;
        }

        saveButton.disabled = true;
        showProfileMessage("Сохраняем изменения...");

        try {
            const response = await fetch("/api/auth/profile", {
                method: "PATCH",
                credentials: "same-origin",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    first_name: firstName,
                    last_name: lastName || null
                })
            });

            const data = await response.json();

            if (!response.ok) {
                const detail = data.detail;

                throw new Error(
                    typeof detail === "string"
                        ? detail
                        : "Не удалось сохранить изменения."
                );
            }

            renderProfile(data.user || data);
            showProfileMessage("Изменения сохранены.", "success");

        } catch (error) {
            showProfileMessage(error.message, "error");

        } finally {
            saveButton.disabled = false;
        }
    });

})();

// ===== КОНЕЦ ПРОФИЛЯ =====


/* ===== TEOLA: ОПЛАТА И ПОДПИСКИ ===== */

(() => {
    const plans = {
        basic: {
            name: "Basic / Базовый",
            price: 399,
            limit: 50
        },
        standard: {
            name: "Standard / Стандарт",
            price: 849,
            limit: 100
        },
        pro: {
            name: "Pro / Профессиональный",
            price: 1490,
            limit: 200
        }
    };

    let selectedPlanCode = null;
    let submitting = false;

    const planName = document.getElementById("payment-plan-name");
    const planPrice = document.getElementById("payment-plan-price");
    const planLimit = document.getElementById("payment-plan-limit");
    const paymentAmount = document.getElementById("payment-amount");

    const createButton = document.getElementById(
        "create-payment-request-button"
    );

    const backButton = document.getElementById("payment-back-button");
    const paidButton = document.getElementById("payment-paid-button");

    const instructions = document.getElementById("payment-instructions");
    const message = document.getElementById("payment-message");
    const status = document.getElementById("payment-status");

    if (
        !planName || !planPrice || !planLimit ||
        !paymentAmount || !backButton ||
        !paidButton || !instructions || !message || !status
    ) {
        console.error("TEOLA: Не найдены элементы экрана оплаты.");
        return;
    }

    // Убираем старую кнопку создания заявки.
    if (createButton) {
        createButton.hidden = true;
    }

    function formatPrice(amount) {
        return `${Number(amount).toLocaleString("ru-RU")} ₽`;
    }

    function showMessage(text, isError = false) {
        message.textContent = text;
        message.classList.toggle("is-error", isError);
    }

    function showStatus(text, isError = false) {
        status.textContent = text;
        status.classList.toggle("is-error", isError);
    }

    function renderPlan(code) {
        const plan = plans[code];

        if (!plan) return;

        selectedPlanCode = code;

        planName.textContent = plan.name;
        planPrice.textContent = formatPrice(plan.price);
        planLimit.textContent = `${plan.limit} сообщений в день`;
        paymentAmount.textContent = formatPrice(plan.price);
    }

    function resetPaymentScreen() {
        showMessage("");
        showStatus("");

        instructions.hidden = false;

        submitting = false;
        paidButton.disabled = false;
        paidButton.innerHTML = 'Я оплатил <span>→</span>';
    }

    // Выбор тарифа — только выбор, без создания заявки.
    document.querySelectorAll("[data-plan]").forEach(button => {
        button.addEventListener("click", () => {
            const code = button.dataset.plan;

            if (!plans[code]) {
                showMessage("Не удалось определить тариф.", true);
                return;
            }

            renderPlan(code);
            resetPaymentScreen();

            showStatus(
                "После перевода нажми «Я оплатил». Оплата будет проверена вручную."
            );

            showView("payment");
        });
    });

    // Возвращаемся к тарифам.
    backButton.addEventListener("click", () => {
        showView("subscription");
    });

    // Заявка создаётся только после нажатия «Я оплатил».
    paidButton.addEventListener("click", async () => {
        if (!selectedPlanCode || submitting) return;

        submitting = true;
        paidButton.disabled = true;

        showMessage("");
        showStatus("Отправляем заявку на проверку...");

        try {
            const result = await apiRequest(
                "/api/subscription/request",
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({
                        plan_code: selectedPlanCode
                    })
                }
            );

            showMessage(
                `Заявка №${result.request_id} отправлена.`
            );

            showStatus(
                "Ожидает проверки. После подтверждения оплаты тариф будет подключён."
            );

            paidButton.textContent = "Заявка отправлена";

        } catch (error) {
            if (error.status === 409) {
                try {
                    const request = await apiRequest(
                        "/api/subscription/my-request"
                    );

                    const oldPlan = plans[request.plan_code];

                    showMessage(
                        `У тебя уже есть заявка на тариф ${
                            oldPlan ? oldPlan.name : request.plan_code
                        }.`
                    );

                    showStatus(
                        `Заявка №${request.request_id} ожидает ручной проверки. Сумма: ${formatPrice(request.amount)}.`
                    );

                } catch (loadError) {
                    showMessage(error.message, true);
                    showStatus("");
                }

            } else {
                showMessage(error.message, true);
                showStatus("");
            }

            paidButton.disabled = true;

        } finally {
            submitting = false;
        }
    });

})();

/* ===== КОНЕЦ ОПЛАТЫ И ПОДПИСОК ===== */


document.getElementById('current-year').textContent = new Date().getFullYear();

// Вход через Google
const googleLoginButton = document.querySelector('.google-login');

if (googleLoginButton) {
    googleLoginButton.addEventListener('click', () => {
        window.location.href = '/api/auth/google';
    });
}

// Вход через Яндекс
const yandexLoginButton = document.querySelector('.yandex-login');

if (yandexLoginButton) {
    yandexLoginButton.addEventListener('click', () => {
        window.location.href = '/api/auth/yandex';
    });
}