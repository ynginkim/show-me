(() => {
  const phone = document.body.classList.contains("phone");
  const add = (parent, tag, text = "", cls = "") => {
    const el = document.createElement(tag);
    el.textContent = text;
    el.className = cls;
    parent.append(el);
    return el;
  };
  async function api(url, auth, data) {
    const res = await fetch(url, {
      method: data ? "POST" : "GET",
      body: JSON.stringify(data),
      headers: { Authorization: auth },
      signal: AbortSignal.timeout(5000),
      redirect: "error",
      cache: "no-store",
    });
    if (!res.ok) throw Error(String(res.status));
    return res.json();
  }
  const academic = () => document.documentElement.dataset.style === "academic";
  function academicRows(root, s, can, vote) {
    const { options, result, prior } = s;
    const comparison = Boolean(prior);
    if (result && !phone) {
      const labels = add(root, "div", "", "live-columns live-labels");
      for (const label of [
        "응답 항목",
        "응답 분포",
        ...(comparison ? ["사전"] : []),
        comparison ? "사후" : "인원",
        "비율",
      ])
        add(labels, "span", label);
    }
    const base = prior?.reduce((sum, n) => sum + n, 0);
    options.forEach((text, i) => {
      const correct = result?.answer === i;
      const row = add(
        root,
        can ? "button" : "div",
        "",
        "live-columns live-choice",
      );
      if (can) row.onclick = () => vote({ value: i });
      const label = add(row, "span", "", "live-item");
      if (s.type !== "scale")
        add(label, "small", String(i + 1).padStart(2, "0"));
      add(label, "span", text);
      if (correct) {
        row.classList.add("correct");
        add(label, "b", "정답");
      }
      if (!result) return;
      const n = result.counts[i];
      const pct = Math.round((100 * n) / (s.count || 1));
      const plot = add(row, "span", "", "live-plot");
      if (comparison) {
        add(plot, "i", "", "prior").style.width =
          (100 * prior[i]) / (base || 1) + "%";
        add(
          row,
          "span",
          (phone ? "사전 " : "") + prior[i] + "명",
          "live-before",
        );
      }
      add(plot, "i").style.width = pct + "%";
      add(row, "span", (phone && comparison ? "사후 " : "") + n + "명");
      add(row, "b", pct + "%");
    });
  }
  function draw(root, s, vote) {
    root.replaceChildren();
    if (!s.type) return;
    const { result, mine = [], closed, options } = s;
    const can = vote && !closed && !mine.includes("");
    if (!academic() && s.count !== undefined)
      add(
        root,
        "strong",
        (closed ? "결과" : mine.includes("") ? "응답 완료" : "참여 중") +
          " · " +
          s.count +
          "명",
      );
    if (academic()) {
      root.dataset.phase = closed ? "closed" : "open";
      if (!phone) {
        const slide = root.closest(".slide");
        const title = slide.querySelector("h2.t");
        if (title && slide.dataset.openTitle)
          title.textContent = closed
            ? slide.dataset.title
            : slide.dataset.openTitle;
      }
      root.classList.toggle("has-prior", Boolean(s.prior));
      root.classList.toggle("has-result", Boolean(result));
      root.style.setProperty("--choices", options?.length || 1);
      if (options) return academicRows(root, s, can, vote);
    }
    options?.forEach((option, i) => {
      const row = add(
        root,
        can ? "button" : "div",
        (result?.answer === i ? "✓ 정답 · " : "") + option,
        "live-row",
      );
      if (can) row.onclick = () => vote({ value: i });
      if (result) {
        const n = result.counts[i];
        const percent = Math.round((100 * n) / (s.count || 1));
        add(
          row,
          "b",
          (s.prior ? "사전 " + s.prior[i] + "명 → " : "") +
            n +
            "명 · " +
            percent +
            "%",
        );
        add(row, "i").style.width = percent + "%";
      }
    });
    if (!options && can) {
      const form = add(root, "form");
      const input = add(form, "input");
      input.required = true;
      input.maxLength = s.type === "word" ? 24 : 150;
      input.placeholder = s.type === "word" ? "한 단어" : "익명 질문";
      add(form, "button", "보내기");
      form.onsubmit = (e) => {
        e.preventDefault();
        vote({ value: input.value });
      };
    }
    if (result?.items) {
      const list = add(
        root,
        "div",
        "",
        s.type === "word" ? "live-cloud" : "live-list",
      );
      for (const { text, n, id } of result.items) {
        const question = academic() && s.type === "questions";
        const item = add(list, "div", question ? "" : text + " · " + n);
        if (question) {
          add(item, "span", text);
          add(item, "b", "추천 " + n);
        }
        if (s.type === "word")
          item.style.fontSize = Math.min(2, 1 + Math.log2(n) * 0.25) + "em";
        else if (vote && !closed && s.own !== id && !mine.includes(String(id)))
          add(item, "button", "추천").onclick = () => vote({ target: id });
      }
    }
  }
  async function audience() {
    const id = new URL(location.href).searchParams.get("room");
    const status = document.querySelector("#status"),
      page = document.querySelector("article");
    if (!/^[a-f0-9-]{36}$/.test(id)) {
      status.textContent = "강의 QR로 입장하세요";
      return;
    }
    let person;
    try {
      person = localStorage[id] ??= crypto.randomUUID();
    } catch {
      status.textContent = "저장 공간 접근을 허용해 주세요";
      return;
    }
    const call = (data) => api("/api/" + id, "Guest " + person, data);
    let last = "",
      pending = false,
      error = "";
    while (true) {
      try {
        const s = await call();
        if (s.ended) {
          status.classList.remove("live-ok");
          status.textContent = "강의 종료";
          page.replaceChildren();
          return;
        }
        const saved = s.academic && s.type && !s.closed && s.mine?.includes("");
        const phase =
          s.academic && s.type
            ? s.closed
              ? " · 결과"
              : saved
                ? " · 응답 완료"
                : ""
            : "";
        const message =
          (s.number
            ? "강의 · " + s.number + "장"
            : "시작을 기다리고 있습니다") +
          " " +
          error +
          phase;
        if (status.textContent !== message) status.textContent = message;
        const key = JSON.stringify(s);
        status.classList.toggle("live-ok", !!s.academic && !error && !saved);
        if (s.number && key !== last && !pending) {
          const draft = page.querySelector("input");
          const preserve = draft && page.dataset.rev === String(s.revision);
          const focused = draft && document.activeElement === draft;
          page.dataset.rev = s.revision;
          page.replaceChildren();
          document.documentElement.dataset.style = s.academic ? "academic" : "";
          if (s.academic) {
            const header = add(page, "header");
            add(header, "strong", s.academic.unit || "강의");
            add(header, "span", s.number + " / " + s.academic.total);
          }
          const openTitle = s.type && !s.closed && s.academic?.openTitle;
          add(page, "h1", openTitle || s.title);
          if (s.body && (!s.academic || !s.type || (!s.closed && !openTitle)))
            add(page, "p", s.body);
          draw(add(page, "section"), s, async (payload) => {
            if (pending) return;
            pending = true;
            // Keep the draft editable while a recommendation is in flight.
            const buttons = page.querySelectorAll("button");
            for (const button of buttons) button.disabled = true;
            page.setAttribute("aria-busy", "true");
            try {
              await call({ action: "vote", revision: s.revision, ...payload });
              error = "";
              status.textContent = "저장 완료";
            } catch {
              error = "전송 실패 · 중복 또는 마감을 확인하세요";
              status.classList.remove("live-ok");
              status.textContent = error;
            } finally {
              pending = false;
              for (const button of buttons) button.disabled = false;
              page.removeAttribute("aria-busy");
            }
          });
          const input = page.querySelector("input");
          if (input && preserve) {
            input.value = draft.value;
            if (focused) input.focus();
          }
          last = key;
        }
      } catch {
        status.classList.remove("live-ok");
        status.textContent = "연결을 다시 시도합니다";
      }
      await new Promise((r) => setTimeout(r, 1300));
    }
  }
  if (phone) {
    audience();
    return;
  }
  // Register before show-me.js so a poll can consume the first forward key.
  let polling = false;
  let connection = null,
    practice = false,
    epoch = 0,
    busy = false,
    dirty = false,
    view = {},
    last = "";
  const rehearsal = new Map();
  const status = add(document.body, "div", "", "live-status");
  const qr = add(document.body, "img", "", "live-qr");
  qr.hidden = true;
  qr.alt = "참여 QR";
  function page() {
    const number = ShowMe.current(),
      el = ShowMe.slides[number - 1];
    const definition = el.querySelector("script[data-poll]");
    const poll = definition ? JSON.parse(definition.textContent) : {};
    return {
      ...poll,
      academic: academic()
        ? {
            total: ShowMe.slides.length,
            openTitle: el.dataset.openTitle,
            unit: el.querySelector(":scope > header strong")?.textContent || "",
          }
        : undefined,
      number,
      title: el.dataset.title,
      body: el.dataset.phone || "",
    };
  }
  function slot(el) {
    return el.querySelector("[data-results]");
  }
  function disconnect() {
    epoch++;
    busy = false;
    staticSlides();
    connection = null;
    practice = false;
    dirty = false;
    view = {};
    last = "";
    qr.hidden = true;
    status.textContent = "";
  }
  function report(data) {
    const link = add(document.body, "a");
    link.href = URL.createObjectURL(
      new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
    );
    link.download = "show-me-report.json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 10000);
    link.remove();
    disconnect();
    status.textContent = "강의 종료 · 보고서 저장";
  }
  async function sync(command) {
    if (!connection && !practice) return;
    if (busy) {
      if (command === "show") dirty = true;
      return;
    }
    const ticket = ++epoch;
    busy = Boolean(command);
    const active = connection;
    try {
      const slide = page();
      let s;
      if (practice) {
        if (command === "end") {
          disconnect();
          return;
        }
        s = rehearsal.get(slide.number) || { ...slide, count: 0 };
        if (command === "reset") s = { ...slide, count: 0 };
        if (command === "close") {
          const counts = s.options?.map((_, i) => i + 1);
          s = {
            ...slide,
            closed: true,
            count: counts?.reduce((a, b) => a + b, 0) ?? 2,
            result: {
              counts,
              answer: s.answer,
              items: counts ? undefined : [{ text: "연습", n: 2 }],
            },
            prior: rehearsal.get(s.before)?.result?.counts,
          };
        }
        rehearsal.set(slide.number, s);
      } else {
        const call = (data) => api(active.url, active.auth, data);
        if (!command) {
          polling = true;
          try {
            s = await call();
          } finally {
            polling = false;
          }
        } else {
          if (command === "show") {
            const current = await call();
            if (ticket !== epoch) return;
            view = current;
          }
          if (ticket !== epoch) return;
          s = view.ended
            ? view
            : await call({
                action: command,
                revision: view.revision,
                slide: command === "show" ? slide : undefined,
              });
        }
        if (ticket !== epoch) return;
        if (s.ended) {
          if (!s.report) throw Error();
          report(s.report);
          return;
        }
      }
      view = s;
      if (s.number !== ShowMe.current()) {
        dirty = true;
        return;
      }
      status.textContent = practice
        ? "리허설 · 예시 수치"
        : academic() && s.type && !s.closed
          ? "실시간 · " + s.count + "명 참여 · → 마감 · Q 참여 QR"
          : "실시간 · " + (s.type && !s.closed ? "→ 마감" : "Q 참여 QR");
      const key = JSON.stringify(s);
      const root = slot(ShowMe.slides[s.number - 1]);
      if (root && last !== key) draw(root, s);
      last = key;
    } catch (e) {
      if (ticket === epoch) {
        status.textContent = "동기화 실패 · 재시도 중 · L 연결 해제";
        view = {};
        dirty = true;
      }
    } finally {
      if (ticket === epoch) busy = false;
    }
  }
  function staticSlides() {
    ShowMe.slides.forEach((el, i) => {
      const def = el.querySelector("script[data-poll]");
      if (def) draw(slot(el), JSON.parse(def.textContent));
    });
  }
  document.addEventListener("DOMContentLoaded", () => {
    staticSlides();
    if (academic()) {
      const stage = document.querySelector("#stage");
      // The footer is fixed to the window, but the deck uses scaled slide units.
      const fitFooter = () => {
        const bottom = stage.getBoundingClientRect().bottom;
        const top = status.getBoundingClientRect().top;
        const inset = status.offsetHeight
          ? Math.max(0, (bottom - top) / ShowMe.scale)
          : 50;
        stage.style.setProperty("--live-footer", inset + "px");
      };
      new ResizeObserver(fitFooter).observe(status);
      window.addEventListener("resize", fitFooter);
    }
    setInterval(() => {
      if (busy || polling) return;
      const command = dirty ? "show" : undefined;
      dirty = false;
      sync(command);
    }, 1500);
  });
  document.addEventListener("showme:change", () => {
    last = "";
    sync("show");
  });
  function login() {
    const dialog = add(document.body, "dialog");
    const form = add(dialog, "form");
    form.method = "dialog";
    const file = add(add(form, "label", "발표자 연결 파일"), "input");
    file.type = "file";
    file.accept = ".json";
    add(form, "label", "또는 기존 발표자 연결 주소");
    const input = add(form, "input");
    input.type = "password";
    input.autocomplete = "off";
    add(form, "button", "연결");
    dialog.onclose = async () => {
      dialog.remove();
      if (!dialog.returnValue) return;
      try {
        let address = input.value;
        const selected = file.files[0];
        if (selected) {
          if (selected.size > 4096) throw Error();
          const { origin, id, secret } = JSON.parse(await selected.text());
          if (
            new URL(origin).origin !== origin ||
            !/^[a-f0-9-]{36}$/.test(id) ||
            !/^[a-f0-9-]{36}$/.test(secret)
          )
            throw Error();
          address = origin + "/api/" + id + "#" + secret;
        }
        const u = new URL(address);
        if (
          !/^\/api\/[a-f0-9-]{36}$/.test(u.pathname) ||
          !/^#[a-f0-9-]{36}$/.test(u.hash) ||
          !(
            u.protocol === "https:" ||
            ["localhost", "127.0.0.1"].includes(u.hostname)
          )
        )
          throw Error();
        connection = {
          url: u.origin + u.pathname,
          auth: "Bearer " + u.hash.slice(1),
        };
        qr.src = connection.url + "?qr";
        qr.hidden = false;
        sync("show");
      } catch {
        status.textContent = "발표자 파일 또는 주소를 확인하세요";
      }
    };
    form.querySelector("button").value = "connect";
    dialog.showModal();
  }
  window.addEventListener(
    "keydown",
    (e) => {
      if (
        e.ctrlKey ||
        e.metaKey ||
        e.altKey ||
        document.querySelector("#sm-blank.on,#lb.on,#ov.on")
      )
        return;
      if (
        e.target.closest?.("dialog,input,textarea,select,[contenteditable]")
      ) {
        e.stopImmediatePropagation();
        return;
      }
      const key = e.key.toLowerCase();
      const forward = ["arrowright", "pagedown", " "].includes(key);
      const running = connection || practice;
      if (!running && key !== "l" && key !== "h") return;
      if (
        forward &&
        (!page().type ||
          (view.number === ShowMe.current() && view.closed && !busy))
      )
        return;
      if (!forward && !["l", "h", "q", "r", "e"].includes(key)) return;
      e.preventDefault();
      e.stopImmediatePropagation();
      if (e.repeat) return;
      if (key === "l") {
        if (running) disconnect();
        else login();
        return;
      }
      if (!running) {
        practice = true;
        rehearsal.clear();
        sync("show");
        return;
      }
      if (key === "q" && connection) qr.hidden = !qr.hidden;
      if (busy || view.number !== ShowMe.current()) return;
      if (key === "e" && e.shiftKey && confirm("강의를 종료할까요?"))
        sync("end");
      if (!view.type) return;
      if (
        key === "r" &&
        confirm("이전 응답을 보고서에 보관하고 다시 받을까요?")
      )
        sync("reset");
      if (forward) sync("close");
    },
    true,
  );
})();
