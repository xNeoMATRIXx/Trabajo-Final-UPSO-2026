/* main.js — todo el frontend en JS puro, sin build. Sirve para index.html y public.html. */

/* API helper — fetch wrapper con token y manejo de errores. */
(function (global) {
  "use strict";

  // Cambiá esta constante si el backend corre en otro host/puerto.
  const isLocal = ["localhost", "127.0.0.1", ""].includes(location.hostname) || location.protocol === "file:";
  const DEFAULT_URL = isLocal ? "http://localhost:5000" : location.origin + "/api";
  const BASE_URL = (localStorage.getItem("API_BASE_URL") || DEFAULT_URL).replace(/\/$/, "");

  function getToken() { return localStorage.getItem("token"); }
  function setToken(t) { localStorage.setItem("token", t); }
  function clearToken() { localStorage.removeItem("token"); localStorage.removeItem("user"); }
  function getUser() { try { return JSON.parse(localStorage.getItem("user") || "null"); } catch (e) { return null; } }
  function setUser(u) { localStorage.setItem("user", JSON.stringify(u)); }

  async function request(path, { method = "GET", body, auth = true, headers } = {}) {
    const h = Object.assign({ "Content-Type": "application/json" }, headers || {});
    if (auth && getToken()) h["Authorization"] = "Bearer " + getToken();

    const res = await fetch(BASE_URL + path, {
      method,
      headers: h,
      body: body ? JSON.stringify(body) : undefined,
    });

    const text = await res.text();
    let data; try { data = text ? JSON.parse(text) : null; } catch (e) { data = { raw: text }; }
    if (!res.ok) {
      const err = new Error((data && (data.error || data.mensaje)) || ("HTTP " + res.status));
      err.status = res.status;
      err.payload = data;
      throw err;
    }
    return data;
  }

  global.API = {
    BASE_URL,
    getToken, setToken, clearToken,
    getUser, setUser,
    get:    (p, opts) => request(p, Object.assign({ method: "GET" }, opts || {})),
    post:   (p, body, opts) => request(p, Object.assign({ method: "POST", body }, opts || {})),
    put:    (p, body, opts) => request(p, Object.assign({ method: "PUT", body }, opts || {})),
    del:    (p, opts) => request(p, Object.assign({ method: "DELETE" }, opts || {})),
  };

  // Toast helper
  global.toast = function (msg, kind) {
    const el = document.getElementById("toast");
    if (!el) return alert(msg);
    el.textContent = msg;
    el.className = "toast " + (kind || "");
    el.classList.remove("hidden");
    clearTimeout(global.__toastTimer);
    global.__toastTimer = setTimeout(() => el.classList.add("hidden"), 2800);
  };
})(window);


/* Autenticación: tabs, login, register, logout, delete account. */
(function () {
  "use strict";
  if (!document.getElementById("view-panel")) return;

  const viewAuth = document.getElementById("view-auth");
  const viewPanel = document.getElementById("view-panel");
  const userChip = document.getElementById("user-chip");
  const btnLogout = document.getElementById("btn-logout");
  const btnDeleteAccount = document.getElementById("btn-delete-account");

  const tabs = document.querySelectorAll(".auth-tabs .tab");
  const formLogin = document.getElementById("form-login");
  const formRegister = document.getElementById("form-register");
  const authMsg = document.getElementById("auth-msg");

  function setMsg(text, kind) {
    authMsg.textContent = text || "";
    authMsg.className = "form-msg " + (kind || "");
  }

  function validEmail(value) {
    return /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(String(value || "").trim());
  }

  function validUsername(value) {
    return /^[a-zA-Z0-9_-]{3,30}$/.test(String(value || ""));
  }

  tabs.forEach((t) => t.addEventListener("click", () => {
    tabs.forEach(x => x.classList.toggle("active", x === t));
    const which = t.dataset.tab;
    formLogin.classList.toggle("hidden", which !== "login");
    formRegister.classList.toggle("hidden", which !== "register");
    setMsg("");
  }));

  formLogin.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(formLogin);
    const email = String(fd.get("email") || "").trim();
    const password = String(fd.get("password") || "");
    if (!email || !validEmail(email) || email.length > 190) {
      setMsg("Ingresá un email válido.", "error");
      return;
    }
    if (!password.trim() || new TextEncoder().encode(password).length > 72) {
      setMsg("Ingresá una contraseña válida (hasta 72 bytes).", "error");
      return;
    }
    setMsg("Iniciando sesión...", "");
    try {
      const data = await window.API.post("/auth/login", {
        email,
        password,
      }, { auth: false });
      window.API.setToken(data.token);
      window.API.setUser(data.user);
      showPanel();
    } catch (err) {
      setMsg(traducirError(err), "error");
    }
  });

  formRegister.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(formRegister);
    const email = String(fd.get("email") || "").trim();
    const username = String(fd.get("username") || "");
    const password = String(fd.get("password") || "");
    const nombre = String(fd.get("nombre") || "").trim();
    const bio = String(fd.get("bio") || "").trim();
    if (!email || !validEmail(email) || email.length > 190) {
      setMsg("Ingresá un email válido de hasta 190 caracteres.", "error");
      return;
    }
    if (!validUsername(username)) {
      setMsg("El username debe tener entre 3 y 30 caracteres: letras, números, _ o -.", "error");
      return;
    }
    if (password.length < 6 || new TextEncoder().encode(password).length > 72) {
      setMsg("La contraseña debe tener al menos 6 caracteres y no superar 72 bytes.", "error");
      return;
    }
    if (nombre.length > 120 || bio.length > 5000) {
      setMsg("El nombre admite hasta 120 caracteres y la biografía hasta 5000.", "error");
      return;
    }
    setMsg("Creando cuenta...", "");
    try {
      const data = await window.API.post("/auth/register", {
        email,
        username,
        password,
        nombre: nombre || null,
        bio: bio || null,
      }, { auth: false });
      window.API.setToken(data.token);
      window.API.setUser(data.user);
      showPanel();
    } catch (err) {
      setMsg(traducirError(err), "error");
    }
  });

  btnLogout.addEventListener("click", () => {
    window.API.clearToken();
    showAuth();
  });

  btnDeleteAccount.addEventListener("click", async () => {
    if (!confirm("¿Seguro que querés eliminar tu cuenta? Esta acción es irreversible.")) return;
    try {
      await window.API.del("/auth/me");
      window.toast("Cuenta eliminada", "ok");
      window.API.clearToken();
      showAuth();
    } catch (err) {
      window.toast("Error: " + err.message, "error");
    }
  });

  function traducirError(err) {
    const m = (err.payload && (err.payload.error || err.payload.mensaje)) || err.message;
    const map = {
      email_invalido: "El email no es válido.",
      username_invalido: "Username inválido (3-30 caracteres, letras/números/_/-).",
      password_invalido: "La contraseña debe tener al menos 6 caracteres.",
      email_ya_registrado: "Ese email ya está registrado.",
      username_ya_usado: "Ese username ya está en uso.",
      credenciales_invalidas: "Email o contraseña incorrectos.",
      token_expired: "Tu sesión expiró, ingresá otra vez.",
    };
    return map[m] || m;
  }

  const formProfile = document.getElementById("form-profile");
  const profileMsg = document.getElementById("profile-msg");

function renderProfile(user) {
  userChip.textContent = "@" + user.username;

  document.getElementById("panel-username").textContent =
    user.nombre || user.username;

  document.getElementById("panel-email").textContent =
    user.email;

  document.getElementById("panel-public-link").href =
    "public.html?u=" + encodeURIComponent(user.username);

  for (const field of ["nombre", "username", "email", "bio"]) {
    formProfile.elements.namedItem(field).value =
      user[field] ?? "";
  }
}

formProfile.addEventListener("submit", async (event) => {
  event.preventDefault();

  const data = new FormData(formProfile);
  const email = String(data.get("email") ?? "").trim();
  const username = String(data.get("username") ?? "").trim();
  const nombre = String(data.get("nombre") ?? "").trim();
  const bio = String(data.get("bio") ?? "").trim();
  if (!formProfile.reportValidity()) return;
  if (!email || !validEmail(email) || email.length > 190) {
    profileMsg.textContent = "Ingresá un email válido de hasta 190 caracteres.";
    profileMsg.className = "form-msg error";
    return;
  }
  if (!validUsername(username)) {
    profileMsg.textContent = "El username debe tener entre 3 y 30 caracteres: letras, números, _ o -.";
    profileMsg.className = "form-msg error";
    return;
  }
  if (nombre.length > 120 || bio.length > 5000) {
    profileMsg.textContent = "El nombre admite hasta 120 caracteres y la biografía hasta 5000.";
    profileMsg.className = "form-msg error";
    return;
  }
  const button = formProfile.querySelector(
    'button[type="submit"]'
  );

  button.disabled = true;
  profileMsg.textContent = "Guardando perfil...";
  profileMsg.className = "form-msg";

  try {
    const response = await window.API.put("/auth/me", {
      email,
      username,
      nombre: nombre || null,
      bio: bio || null,
    });

    // Actualizar los datos guardados en el navegador.
    window.API.setUser(response.user);

    // Actualizar el formulario, el panel y el enlace público.
    renderProfile(response.user);

    profileMsg.textContent = "Perfil actualizado.";
    profileMsg.className = "form-msg ok";
  } catch (err) {
    const messages = {
      email_invalido:
        "Ingresá un email válido de hasta 190 caracteres.",
      username_invalido:
        "El username debe tener entre 3 y 30 caracteres: letras, números, _ o -.",
      nombre_invalido:
        "El nombre puede tener hasta 120 caracteres.",
      bio_invalida:
        "La biografía puede tener hasta 5000 caracteres.",
      email_ya_registrado:
        "Ese email pertenece a otra cuenta.",
      username_ya_usado:
        "Ese username pertenece a otra cuenta.",
      email_o_username_ya_utilizado:
        "El email o username ya está en uso.",
      usuario_no_encontrado:
        "La cuenta ya no existe.",
      token_expired:
        "La sesión venció. Volvé a iniciar sesión.",
      token_invalid:
        "La sesión no es válida. Volvé a iniciar sesión.",
      auth_required:
        "Iniciá sesión para guardar el perfil.",
    };

    profileMsg.textContent =
      messages[err.message] || err.message;

    profileMsg.className = "form-msg error";
  } finally {
    button.disabled = false;
  }
});

function showPanel() {
    const user = window.API.getUser();

    if (!user) {
      showAuth();
      return;
    }

    viewAuth.classList.add("hidden");
    viewPanel.classList.remove("hidden");
    userChip.classList.remove("hidden");
    btnLogout.classList.remove("hidden");

    renderProfile(user);

    profileMsg.textContent = "";
    profileMsg.className = "form-msg";

    // Inicializar secciones
    window.Skills.init();
    window.Projects.init();
  }

  function showAuth() {
    viewPanel.classList.add("hidden");
    viewAuth.classList.remove("hidden");
    userChip.classList.add("hidden");
    btnLogout.classList.add("hidden");
    setMsg("");
    formLogin.reset();
    formRegister.reset();
  }

  // Auto-login si hay token guardado.
  window.addEventListener("DOMContentLoaded", async () => {
    if (!window.API.getToken()) return;
    try {
      const data = await window.API.get("/auth/me");
      window.API.setUser(data.user);
      showPanel();
    } catch (e) {
      window.API.clearToken();
    }
  });

  window.Auth = { showAuth, showPanel };
})();


/* Gestión de habilidades: agregar, cambiar nivel, eliminar. */
(function () {
  "use strict";
  if (!document.getElementById("view-panel")) return;

  const selector = document.getElementById("sel-habilidad");
  const formSkill = document.getElementById("form-skill");
  const list = document.getElementById("list-skills");
  const addButton = formSkill.querySelector('button[type="submit"]');

  const NIVELES = ["basico", "intermedio", "avanzado"];
  let tecnologias = [];
  let habilidades = [];
  let lenguajes = [];

  function key(h) {
    return h.tipo + ":" + h.elemento_id;
  }

  function path(h) {
    return "/habilidades/" + h.tipo + "/" + h.elemento_id;
  }

  function catalogHasElement(tipo, id) {
    const items = tipo === "lenguaje" ? lenguajes : tecnologias;
    return items.some(item => item.id === id);
  }

  async function init() {
    try {
      [lenguajes, tecnologias, habilidades] = await Promise.all([
        window.API.get("/lenguajes", { auth: false }),
        window.API.get("/tecnologias", { auth: false }),
        window.API.get("/habilidades"),
      ]);
      render();
    } catch (err) {
      selector.replaceChildren();
      addButton.disabled = true;
      list.textContent = "No se pudieron cargar las habilidades.";
      window.toast(err.message, "error");
    }
  }

  function render() {
    const used = new Set(habilidades.map(key));
    selector.replaceChildren();
    for (const [tipo, label, items] of [
      ["lenguaje", "Lenguajes", lenguajes],
      ["tecnologia", "Tecnologías", tecnologias],
    ]) {
      const group = document.createElement("optgroup");
      group.label = label;
      for (const item of items) {
        const value = tipo + ":" + item.id;
        if (!used.has(value)) group.appendChild(new Option(item.nombre, value));
      }
      if (group.children.length) selector.appendChild(group);
    }
    addButton.disabled = selector.options.length === 0;
    list.replaceChildren();
    if (!habilidades.length) {
      list.textContent = "Aún no agregaste habilidades.";
      return;
    }
    for (const h of habilidades) {
      const li = document.createElement("li");
      li.className = "skill-chip";
      const name = document.createElement("span");
      name.textContent = (h.tipo === "lenguaje" ? "Lenguaje: " : "Tecnología: ") + h.nombre;
      const level = document.createElement("select");
      level.setAttribute("aria-label", "Nivel de " + h.nombre);
      for (const value of NIVELES) level.appendChild(new Option(value, value));
      level.value = h.nivel;
      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "remove";
      remove.textContent = "×";
      remove.setAttribute("aria-label", "Eliminar " + h.nombre);
      li.append(name, level, remove);
      list.appendChild(li);

      level.addEventListener("change", async () => {
        const previous = h.nivel;
        if (
          !NIVELES.includes(level.value) ||
          !catalogHasElement(h.tipo, h.elemento_id)
        ) {
          level.value = previous;
          window.toast("Seleccioná un nivel y una habilidad válidos del catálogo.", "error");
          return;
        }
        level.disabled = true;
        try {
          const updated = await window.API.put(path(h), { nivel: level.value });
          h.nivel = updated.nivel;
          window.toast("Nivel actualizado", "ok");
        } catch (err) {
          level.value = previous;
          window.toast(err.message, "error");
        } finally {
          level.disabled = false;
        }
      });
      remove.addEventListener("click", async () => {
        if (!confirm("¿Eliminar esta habilidad?")) return;
        remove.disabled = true;
        try {
          await window.API.del(path(h));
          habilidades = habilidades.filter(item => key(item) !== key(h));
          render();
          window.toast("Habilidad eliminada", "ok");
        } catch (err) {
          remove.disabled = false;
          window.toast(err.message, "error");
        }
      });
    }
  }

  formSkill.addEventListener("submit", async (e) => {
    e.preventDefault();
    const [tipo, rawId] = selector.value.split(":");
    const elementId = Number(rawId);
    const level = String(new FormData(formSkill).get("nivel") || "");
    if (
      !["lenguaje", "tecnologia"].includes(tipo) ||
      !Number.isInteger(elementId) ||
      elementId <= 0 ||
      !catalogHasElement(tipo, elementId)
    ) {
      window.toast("Seleccioná una habilidad válida del catálogo.", "error");
      return;
    }
    if (!NIVELES.includes(level)) {
      window.toast("Seleccioná un nivel válido.", "error");
      return;
    }
    addButton.disabled = true;
    try {
      const nueva = await window.API.post("/habilidades", {
        tipo, elemento_id: elementId, nivel: level,
      });
      habilidades.push(nueva);
      render();
      window.toast("Habilidad agregada", "ok");
    } catch (err) {
      window.toast(err.message, "error");
    } finally {
      addButton.disabled = selector.options.length === 0;
    }
  });

  window.Skills = { init };
})();


/* Gestión de proyectos: listado, crear, editar, eliminar. */
(function () {
  "use strict";
  if (!document.getElementById("view-panel")) return;

  const listEl = document.getElementById("list-projects");
  const modal = document.getElementById("modal-project");
  const form = document.getElementById("form-project");
  const btnGuardarProyecto = form.querySelector(
    'button[type="submit"]'
  );
  const btnNew = document.getElementById("btn-new-project");
  const btnClose = document.getElementById("modal-close");
  const btnDelete = document.getElementById("btn-delete-project");
  const btnAddLink = document.getElementById("btn-add-link");
  const listLinks = document.getElementById("list-links");
  const chkLenguajes = document.getElementById("chk-lenguajes");
  const chkTec = document.getElementById("chk-tecnologias");
  const modalTitle = document.getElementById("modal-title");
  const msg = document.getElementById("project-msg");

  const ETAPAS = {
    formulacion: "Formulación", modelado: "Modelado",
    implementacion: "Implementación", testing: "Testing",
    produccion: "Producción", mantenimiento: "Mantenimiento",
  };
  const TIPOS = ["repositorio", "demo", "documentacion", "video", "otro"];

  let proyectos = [];
  let lenguajesCat = [];
  let tecnologiasCat = [];
  let guardandoProyecto = false;

  async function init() {
    await Promise.all([loadCatalogos(), loadProyectos()]);
    renderList();
  }

  async function loadCatalogos() {
    [lenguajesCat, tecnologiasCat] = await Promise.all([
      window.API.get("/lenguajes", { auth: false }),
      window.API.get("/tecnologias", { auth: false }),
    ]);
  }

  async function loadProyectos() {
    proyectos = await window.API.get("/proyectos");
  }

  function renderList() {
    listEl.innerHTML = "";
    if (!proyectos.length) {
      listEl.innerHTML = '<div class="empty">Todavía no tenés proyectos. Creá el primero desde "+ Nuevo proyecto".</div>';
      return;
    }
    proyectos.forEach(p => {
      const card = document.createElement("div");
      card.className = "project-card";
      card.innerHTML = `
        <span class="project-stage">${ETAPAS[p.etapa] || p.etapa}</span>
        <h3>${escapeHtml(p.nombre)}</h3>
        <p class="muted small">${p.descripcion ? escapeHtml(p.descripcion).slice(0, 110) + (p.descripcion.length > 110 ? "…" : "") : "Sin descripción"}</p>
        <div class="project-tags">
          ${p.lenguajes.map(l => `<span class="tag">${escapeHtml(l.nombre)}</span>`).join("")}
          ${p.tecnologias.map(t => `<span class="tag">${escapeHtml(t.nombre)}</span>`).join("")}
        </div>
      `;
      card.addEventListener("click", () => openModal(p));
      listEl.appendChild(card);
    });
  }

  function openModal(proyecto) {
    msg.textContent = "";
    form.reset();
    listLinks.innerHTML = "";
    renderCheckboxes(chkLenguajes, "lenguaje", lenguajesCat, proyecto ? proyecto.lenguajes.map(x => x.id) : []);
    renderCheckboxes(chkTec, "tecnologia", tecnologiasCat, proyecto ? proyecto.tecnologias.map(x => x.id) : []);

    if (proyecto) {
      modalTitle.textContent = "Editar proyecto";
      form.id.value = proyecto.id;
      form.nombre.value = proyecto.nombre;
      form.descripcion.value = proyecto.descripcion || "";
      form.etapa.value = proyecto.etapa;
      form.fecha_deadline.value = (proyecto.fecha_deadline || "").slice(0, 10);
      form.fecha_finalizacion.value = (proyecto.fecha_finalizacion || "").slice(0, 10);
      proyecto.links.forEach(l => addLinkRow(l.tipo, l.url));
      btnDelete.classList.remove("hidden");
    } else {
      modalTitle.textContent = "Nuevo proyecto";
      form.id.value = "";
      btnDelete.classList.add("hidden");
      addLinkRow();
    }
    modal.classList.remove("hidden");
  }

  function closeModal() { modal.classList.add("hidden"); }

  function renderCheckboxes(container, name, items, selectedIds) {
    container.innerHTML = items.map(it => `
      <label><input type="checkbox" name="${name}" value="${it.id}"
        ${selectedIds.includes(it.id) ? "checked" : ""}/> ${it.nombre}</label>
    `).join("");
  }

  function addLinkRow(tipo, url) {
    const row = document.createElement("div");
    row.className = "link-row";
    row.innerHTML = `
      <select class="link-tipo">
        ${TIPOS.map(t => `<option value="${t}" ${t===tipo?"selected":""}>${t}</option>`).join("")}
      </select>
      <input class="link-url" type="url" placeholder="https://..." value="${url ? escapeAttr(url) : ""}" />
      <button type="button" class="icon-btn" aria-label="Quitar">×</button>
    `;
    row.querySelector(".icon-btn").addEventListener("click", () => row.remove());
    listLinks.appendChild(row);
  }

  function collectLinks() {
    return Array.from(listLinks.querySelectorAll(".link-row"))
      .map(r => ({
        tipo: r.querySelector(".link-tipo").value,
        url: r.querySelector(".link-url").value.trim(),
      }))
      .filter(l => l.url);
  }

  function collectChecked(container) {
    return Array.from(container.querySelectorAll("input:checked"))
      .map(i => parseInt(i.value, 10));
  }

  function validDate(value) {
    if (!value) return true;
    if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
    const parsed = new Date(value + "T00:00:00Z");
    return !Number.isNaN(parsed.getTime()) &&
      parsed.toISOString().slice(0, 10) === value;
  }

  function validUrl(value) {
    try {
      const parsed = new URL(value);
      return ["http:", "https:"].includes(parsed.protocol) && Boolean(parsed.hostname);
    } catch (error) {
      return false;
    }
  }

  function validCatalogSelection(ids, catalog) {
    return ids.length > 0 &&
      ids.every(id => Number.isInteger(id) && catalog.some(item => item.id === id));
  }

  function validateProject(payload) {
    const fail = (message) => {
      msg.textContent = message;
      msg.className = "form-msg error";
      return false;
    };
    if (!payload.nombre) return fail("Ingresá el nombre del proyecto.");
    if (payload.nombre.length > 160) return fail("El nombre admite hasta 160 caracteres.");
    if (!Object.prototype.hasOwnProperty.call(ETAPAS, payload.etapa)) {
      return fail("Seleccioná una etapa válida.");
    }
    if (!validCatalogSelection(payload.lenguajes, lenguajesCat)) {
      return fail("Seleccioná al menos un lenguaje válido del catálogo.");
    }
    if (!validCatalogSelection(payload.tecnologias, tecnologiasCat)) {
      return fail("Seleccioná al menos una tecnología válida del catálogo.");
    }
    const rows = Array.from(listLinks.querySelectorAll(".link-row"));
    for (const row of rows) {
      const type = row.querySelector(".link-tipo").value;
      const url = row.querySelector(".link-url").value.trim();
      if (!TIPOS.includes(type)) return fail("Seleccioná un tipo de enlace válido.");
      if (url && !validUrl(url)) {
        return fail("Cada enlace debe ser una URL válida con protocolo http o https.");
      }
    }
    if (!validDate(payload.fecha_deadline) || !validDate(payload.fecha_finalizacion)) {
      return fail("Ingresá fechas válidas.");
    }
    if (
      payload.fecha_deadline &&
      payload.fecha_finalizacion &&
      payload.fecha_deadline < payload.fecha_finalizacion
    ) {
      return fail("El deadline no puede ser anterior a la fecha de finalización.");
    }
    return true;
  }

  btnNew.addEventListener("click", () => openModal(null));
  btnClose.addEventListener("click", closeModal);
  btnAddLink.addEventListener("click", () => addLinkRow());
  modal.addEventListener("click", (e) => { if (e.target === modal) closeModal(); });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    // Ignorar otro envío mientras hay uno pendiente.
    if (guardandoProyecto) return;
    const id = form.id.value;
    const payload = {
      nombre: form.nombre.value.trim(),
      descripcion: form.descripcion.value.trim() || null,
      etapa: form.etapa.value,
      fecha_deadline: form.fecha_deadline.value || null,
      fecha_finalizacion: form.fecha_finalizacion.value || null,
      lenguajes: collectChecked(chkLenguajes),
      tecnologias: collectChecked(chkTec),
      links: collectLinks(),
    };
    if (!validateProject(payload)) return;
    // Bloquear después de superar las validaciones.
    const textoOriginal = btnGuardarProyecto.textContent;

    guardandoProyecto = true;
    btnGuardarProyecto.disabled = true;
    btnGuardarProyecto.textContent = "Guardando...";

    msg.textContent = "Guardando..."; 
    msg.className = "form-msg";
    try {
      if (id) await window.API.put("/proyectos/" + id, payload);
      else await window.API.post("/proyectos", payload);
      await loadProyectos();
      renderList();
      closeModal();
      window.toast(id ? "Proyecto actualizado" : "Proyecto creado", "ok");
    } catch (err) {
      const det = err.payload && err.payload.detalles;
      msg.textContent = det ? (Array.isArray(det) ? det.join(" · ") : typeof det === "object" ? Object.values(det).join(" · ") : String(det)) : err.message;
      msg.className = "form-msg error";
    } finally {
      // Restaurar tanto si salió bien como si hubo un error.
      guardandoProyecto = false;
      btnGuardarProyecto.disabled = false;
      btnGuardarProyecto.textContent = textoOriginal;
    }
  });

  btnDelete.addEventListener("click", async () => {
    const id = form.id.value;
    if (!id) return;
    if (!confirm("¿Eliminar este proyecto?")) return;
    try {
      await window.API.del("/proyectos/" + id);
      proyectos = proyectos.filter(p => p.id != id);
      renderList();
      closeModal();
      window.toast("Proyecto eliminado", "ok");
    } catch (err) {
      window.toast("Error: " + err.message, "error");
    }
  });

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, c => ({ "&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;" }[c]));
  }
  function escapeAttr(s) { return escapeHtml(s); }

  window.Projects = { init };
})();


/* Vista pública: lee ?u=username o /u/<username> y renderiza portafolio. */
(function () {
  "use strict";
  if (!document.getElementById("public-root")) return;

  const root = document.getElementById("public-root");

  function getUsername() {
    const p = new URLSearchParams(location.search);
    if (p.get("u")) return p.get("u");
    const m = location.pathname.match(/\/u\/([^\/?#]+)/);
    return m ? decodeURIComponent(m[1]) : null;
  }

  const ETAPAS = {
    formulacion: "Formulación", modelado: "Modelado",
    implementacion: "Implementación", testing: "Testing",
    produccion: "Producción", mantenimiento: "Mantenimiento",
  };

  function escapeHtml(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, c =>
      ({ "&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;" }[c]));
  }

  function fmtDate(iso) {
    if (!iso) return "—";
    try { 
      const text = String(iso).trim();

      // Detectar fechas sin hora: YYYY-MM-DD.
      const dateOnly = /^\d{4}-\d{2}-\d{2}$/.test(text);

      const date = new Date(
        dateOnly ? `${text}T00:00:00Z` : text
      );

      // Evitar mostrar fechas inválidas.
      if (Number.isNaN(date.getTime())) return "—";

      // Rechazar días inexistentes que JavaScript haya normalizado.
      if (
        dateOnly &&
        date.toISOString().slice(0, 10) !== text
      ) {
        return "—";
      }

      const options = {
        year: "numeric",
        month: "short",
        day: "numeric"
      };

      // Para fechas sin hora, conservar el día original.
      if (dateOnly) {
        options.timeZone = "UTC";
      }

      return date.toLocaleDateString("es-ES", options);
    }
    catch (e) { return iso; }
  }

  async function run() {
    const username = getUsername();
    if (!username) {
      root.innerHTML = '<div class="not-found"><h2>Usá /u/username o ?u=username</h2></div>';
      return;
    }

    let data;
    try {
      data = await window.API.get("/u/" + encodeURIComponent(username), { auth: false });
    } catch (err) {
      if (err.status === 404) {
        root.innerHTML = `<div class="not-found"><h2>No existe <code>@${escapeHtml(username)}</code></h2>
          <p class="muted">Verificá el nombre de usuario.</p></div>`;
      } else {
        root.innerHTML = `<div class="not-found"><h2>Error al cargar</h2><p class="muted">${escapeHtml(err.message)}</p></div>`;
      }
      return;
    }

    const { perfil, habilidades, proyectos } = data;
    document.title = (perfil.nombre || perfil.username) + " — Portfolio";

    root.innerHTML = `
      <section class="profile-header">
        <div class="avatar-initial">${(perfil.nombre || perfil.username || "?").slice(0,1).toUpperCase()}</div>
        <div class="profile-meta">
          <h1>${escapeHtml(perfil.nombre || perfil.username)}</h1>
          <div class="profile-handle">@${escapeHtml(perfil.username)}</div>
          ${perfil.bio ? `<p class="profile-bio">${escapeHtml(perfil.bio)}</p>` : ""}
        </div>
      </section>

      <section class="section-public">
        <h2>Habilidades</h2>
        ${habilidades.length
          ? `<div class="public-skills">${habilidades.map(h => `
              <span class="public-skill">
                ${escapeHtml(h.nombre)}
                <span class="level ${h.nivel}">${h.nivel}</span>
              </span>`).join("")}</div>`
          : `<p class="muted">Sin habilidades cargadas.</p>`}
      </section>

      <section class="section-public">
        <h2>Proyectos (${proyectos.length})</h2>
        ${proyectos.length
          ? `<div class="public-projects">${proyectos.map(p => renderProject(p)).join("")}</div>`
          : `<p class="muted">Sin proyectos cargados.</p>`}
      </section>
    `;
  }

  function renderProject(p) {
    const links = (p.links || []).map(l => `
      <a class="link-pill" href="${escapeHtml(l.url)}" target="_blank" rel="noopener">
        <span class="link-type">${l.tipo}</span> · ${escapeHtml(l.url.replace(/^https?:\/\//, ""))}
      </a>`).join("");
    const lenguajes = (p.lenguajes || []).map(l => `<span class="tag">${escapeHtml(l.nombre)}</span>`).join("");
    const tecnologias = (p.tecnologias || []).map(t => `<span class="tag">${escapeHtml(t.nombre)}</span>`).join("");

    return `
      <article class="public-project">
        <span class="project-stage">${ETAPAS[p.etapa] || p.etapa}</span>
        <h3>${escapeHtml(p.nombre)}</h3>
        ${p.descripcion ? `<p class="project-desc">${escapeHtml(p.descripcion)}</p>` : ""}

        ${lenguajes ? `<div class="project-section-title">Lenguajes</div><div class="project-tags">${lenguajes}</div>` : ""}
        ${tecnologias ? `<div class="project-section-title">Tecnologías</div><div class="project-tags">${tecnologias}</div>` : ""}

        ${links ? `<div class="project-section-title">Links</div><div class="links-list">${links}</div>` : ""}

        <div class="meta-row">
          <span><strong>Creado:</strong> ${fmtDate(p.fecha_creacion)}</span>
          <span><strong>Actualizado:</strong> ${fmtDate(p.fecha_actualizacion)}</span>
          <span><strong>Deadline:</strong> ${fmtDate(p.fecha_deadline)}</span>
          <span><strong>Finalizado:</strong> ${fmtDate(p.fecha_finalizacion)}</span>
        </div>
      </article>
    `;
  }

  window.addEventListener("DOMContentLoaded", run);
})();