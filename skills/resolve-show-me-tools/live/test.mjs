import assert from "node:assert/strict";
import { chromium } from "playwright-core";
import { mkdir, readFile } from "node:fs/promises";
const origin = "http://127.0.0.1:8796";
const out = "../../../examples/live-deck/qa/live";
await mkdir(out, { recursive: true });
const post = (url, auth, data) =>
  fetch(url, {
    method: "POST",
    headers: { Authorization: auth },
    body: JSON.stringify(data),
  });
assert.equal((await post(origin + "/api/new", "Bearer bad")).status, 403);
const create = async () => {
  const response = await post(
    origin + "/api/new",
    "Bearer " + process.env.CREATE_KEY,
  );
  assert.equal(response.status, 200);
  return response.json();
};
const { id, secret } = await create();
const url = origin + "/api/" + id;
const other = await create();
const auth = "Bearer " + secret;
const guest = "Guest " + crypto.randomUUID();
const state = async () => (await fetch(url)).json();
const browser = await chromium.launch({ executablePath: process.env.CHROME });
try {
  const host = await browser.newPage({
    viewport: { width: 1280, height: 720 },
  });
  const mobile = () =>
    browser.newPage({
      viewport: { width: 390, height: 844 },
      isMobile: true,
      hasTouch: true,
    });
  const a = await mobile(),
    b = await mobile();
  const errors = [];
  for (const p of [host, a, b]) {
    p.on("pageerror", (e) => {
      console.error(e);
      errors.push(e);
    });
    p.setDefaultTimeout(10000);
  }
  const key = (k) => host.keyboard.press(k);
  const checkSpacing = async (p, name) => {
    const gaps = await p.evaluate(() => {
      const phone = document.body.classList.contains("phone");
      const slide = document.querySelector(phone ? "article" : ".slide.active");
      const title = slide
        .querySelector(phone ? "h1" : "h2.t")
        .getBoundingClientRect();
      const rows = slide.querySelectorAll(".live-columns");
      const bottom = phone
        ? innerHeight
        : Math.min(
            document.querySelector(".live-status").getBoundingClientRect().top,
            slide.getBoundingClientRect().bottom,
          );
      return [
        rows[0].getBoundingClientRect().top - title.bottom,
        bottom - rows[rows.length - 1].getBoundingClientRect().bottom,
      ];
    });
    console.log(name, gaps);
    if (p !== host) {
      assert(Math.abs(gaps[0] - 26) < 1);
      assert(
        await p.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      );
      return;
    }
    assert(Math.min(...gaps) >= 0 && Math.abs(gaps[0] - gaps[1]) < 2);
  };
  const shot = async (p, name) => {
    await p.waitForTimeout(800);
    if (
      [
        "quiz-open",
        "quiz",
        "phone-quiz",
        "phone-result",
        "phone-narrow",
        "phone-result-narrow",
        "compare",
        "choice",
        "reaction",
        "phone-compare",
      ].includes(name)
    )
      await checkSpacing(p, name);
    await p.screenshot({ path: out + "/" + name + ".png" });
  };
  await host.goto(
    new URL("../../../examples/live-deck/slides/index.html", import.meta.url)
      .href,
  );
  await key("ArrowRight");
  assert.equal(await host.evaluate(() => ShowMe.current()), 2);
  await host.pdf({
    path: out + "/offline.pdf",
    preferCSSPageSize: true,
    printBackground: true,
  });
  await key("ArrowRight");
  await key("ArrowRight");
  await key("h");
  await key("ArrowRight");
  await host.locator(".active [data-phase=closed]").waitFor();
  assert.deepEqual(
    await host.locator(".active .live-choice > b").allTextContents(),
    ["7%", "13%", "20%", "27%", "33%"],
  );
  await key("l");
  await key("Home");
  await key("l");
  await host.locator("dialog input[type=file]").setInputFiles({
    name: "presenter.json",
    mimeType: "application/json",
    buffer: Buffer.from(JSON.stringify({ origin, id, secret })),
  });
  await host.locator("dialog button").click();
  await host.getByText(/실시간/).waitFor();
  await host.waitForFunction(
    () => document.querySelector(".live-qr").naturalWidth > 0,
  );
  await key("q");
  assert(await host.locator(".live-qr").isHidden());
  for (const p of [a, b]) await p.goto(origin + "/?room=" + id);
  await a.getByText(/평균을 믿어도/).waitFor();
  assert(!JSON.stringify(await state()).includes("대표값"));
  const go = async (n) => {
    await key("ArrowRight");
    await a
      .locator("#status")
      .getByText(new RegExp(n + "장"))
      .waitFor();
    await b
      .locator("#status")
      .getByText(new RegExp(n + "장"))
      .waitFor();
    assert.equal((await state()).number, n);
  };
  const close = async () => {
    await key("ArrowRight");
    await host.locator(".active [data-phase=closed]").waitFor();
    await a.locator("section[data-phase=closed]").waitFor();
  };
  const choose = async (p, i) => {
    await p.locator("button").nth(i).tap();
    await p.getByText(/응답 완료/).waitFor();
  };
  await go(2);
  await go(3);
  await go(4);
  await Promise.all([choose(a, 1), choose(b, 2)]);
  await close();
  await go(5);
  await shot(a, "phone-slide");
  await a.context().setOffline(true);
  await a.getByText(/연결을 다시/).waitFor();
  await a.context().setOffline(false);
  await a.getByText(/강의 · 5장/).waitFor();
  await host.context().setOffline(true);
  await host.getByText(/동기화 실패/).waitFor();
  await host.context().setOffline(false);
  await host.getByText(/실시간/).waitFor();
  assert(!JSON.stringify(await state()).includes("전용"));
  await go(6);
  await shot(host, "choice");
  const revision = (await state()).revision;
  const ballot = { revision, action: "vote", value: 1 };
  assert.equal(
    (await post(url, guest, { ...ballot, action: "reset" })).status,
    403,
  );
  assert.equal(
    (await post(url, "Bearer " + other.secret, { revision, action: "end" }))
      .status,
    403,
  );
  assert.equal((await post(url, guest, { ...ballot, value: 99 })).status, 400);
  assert.deepEqual(
    (await Promise.all([post(url, guest, ballot), post(url, guest, ballot)]))
      .map((x) => x.status)
      .sort(),
    [200, 409],
  );
  await choose(a, 0);
  await a.reload();
  await a.getByText(/응답 완료/).waitFor();
  await close();
  assert.equal((await post(url, guest, ballot)).status, 409);
  await go(7);
  await key("ArrowLeft");
  await a.locator("section[data-phase=closed]").waitFor();
  assert.equal((await state()).count, 2);
  host.once("dialog", (d) => d.dismiss());
  await key("r");
  assert.equal((await state()).count, 2);
  host.once("dialog", (d) => d.accept());
  await key("r");
  await a.locator("section[data-phase=open]").waitFor();
  assert.equal((await state()).count, 0);
  await choose(a, 1);
  await close();
  await go(7);
  await shot(host, "quiz-open");
  for (const option of await a.locator("button").all())
    assert((await option.boundingBox()).height >= 48);
  assert.equal(await a.locator("html").getAttribute("data-style"), "academic");
  await shot(a, "phone-quiz");
  assert.match(await a.locator("h1").innerText(), /36분/);
  await b.setViewportSize({ width: 320, height: 640 });
  await shot(b, "phone-narrow");
  assert(
    await b.evaluate(
      () =>
        document.documentElement.scrollWidth <= innerWidth &&
        document.querySelector("h1").getBoundingClientRect().bottom <
          document.querySelector("button").getBoundingClientRect().top,
    ),
  );
  // The last option must still be reachable when the viewport is short.
  await b.setViewportSize({ width: 320, height: 320 });
  assert(
    await b.evaluate(() => {
      const last = document.querySelector("section").lastElementChild;
      last.scrollIntoView({ block: "end" });
      return (
        scrollY > 0 && last.getBoundingClientRect().bottom <= innerHeight + 1
      );
    }),
  );
  await b.setViewportSize({ width: 390, height: 844 });
  await Promise.all([choose(a, 2), choose(b, 1)]);
  const open = await state();
  assert.equal(open.count, 2);
  for (const field of ["answer", "result", "secret", "history", "round"])
    assert(!(field in open));
  await close();
  for (const [client, title, extra] of [
    [a, "h1", "article p,section>strong"],
    [
      host,
      ".active h2.t",
      ".active .live-prompt,.active [data-results]>strong",
    ],
  ]) {
    assert.equal(
      await client.locator(title).innerText(),
      "다섯 사람의 평균 대기 시간은?",
    );
    assert.equal(await client.locator(extra).count(), 0);
    assert.deepEqual(
      await client
        .locator(client === host ? ".active .live-choice>b" : ".live-choice>b")
        .allTextContents(),
      ["0%", "50%", "50%"],
    );
  }
  await shot(host, "quiz");
  await shot(a, "phone-result");
  await b.setViewportSize({ width: 320, height: 640 });
  await b.locator("section[data-phase=closed]").waitFor();
  await shot(b, "phone-result-narrow");
  await b.setViewportSize({ width: 390, height: 844 });
  await go(8);
  await go(9);
  const send = async (p, text) => {
    await p.locator("input").fill(text);
    await p.getByText("보내기").tap();
    await p.getByText("응답 완료", { exact: false }).waitFor();
  };
  await Promise.all([send(a, "이상값"), send(b, "이상값")]);
  assert(!(await state()).result);

  for (const word of ["극단값", "이상치", "이상값", "예외", "극단값", "편차"])
    assert.equal(
      (
        await post(url, "Guest " + crypto.randomUUID(), {
          action: "vote",
          revision: (await state()).revision,
          value: word,
        })
      ).status,
      200,
    );
  await close();
  assert.equal((await state()).result.items[0].n, 3);
  await shot(host, "word");
  await go(10);
  await shot(host, "interpretation");
  await go(11);
  await choose(a, 0);
  await close();
  await shot(host, "reaction");
  await go(12);
  const question = { action: "vote", revision: (await state()).revision };
  for (const value of ["   ", "a".repeat(151), "a\u202eb"]) {
    assert.equal((await post(url, guest, { ...question, value })).status, 400);
  }
  await send(a, "<img src=x onerror=alert(1)>");
  assert.equal(await a.getByRole("button", { name: "추천" }).count(), 0);
  await b.getByRole("button", { name: "추천" }).tap();
  await b.getByText("추천 1").waitFor();
  assert.equal(await b.locator("img").count(), 0);
  await close();
  host.once("dialog", (d) => d.accept());
  await key("r");
  await a.locator("section[data-phase=open]").waitFor();
  assert.equal((await state()).count, 0);
  await send(a, "대기 시간이 얼마나 길어지면 중앙값도 달라지나요?");
  await shot(b, "phone-question");
  // Reproduce a slow recommendation followed by a quickly typed question.
  await b.route(url, async (route) => {
    const request = route.request();
    if (request.method() === "POST" && request.postData()?.includes('"target"'))
      await new Promise((resolve) => setTimeout(resolve, 1400));
    await route.continue();
  });
  await b.getByRole("button", { name: "추천" }).tap();
  assert(await b.getByText("보내기").isDisabled());
  await send(b, "평균이 더 유용한 상황은 언제인가요?");
  assert.equal((await state()).result.items[0].n, 1);
  await b.unroute(url);
  await close();
  await shot(host, "questions");
  await go(13);
  await Promise.all([choose(a, 4), choose(b, 3)]);
  await close();
  await shot(host, "compare");
  await shot(a, "phone-compare");
  await b.setViewportSize({ width: 320, height: 640 });
  await b.locator(".has-prior").waitFor();
  assert(
    await b.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
  );
  assert.deepEqual((await state()).prior, [0, 1, 1, 0, 0]);
  host.once("dialog", (d) => d.accept());
  const download = host.waitForEvent("download");
  await key("Shift+e");
  const report = JSON.parse(await readFile(await (await download).path()));
  assert.equal(report.length, 7);
  assert.equal(report[1].rounds.length, 2);
  assert.deepEqual(await state(), { ended: true });
  assert.equal((await post(url, auth, { action: "reset" })).status, 409);
  assert.deepEqual(await (await fetch(origin + "/api/" + other.id)).json(), {
    revision: 0,
  });
  // Exercise overflow on an isolated rehearsal after the session has ended.
  await host.reload();
  await host.evaluate(() => {
    ShowMe.go(7);
    const slide = ShowMe.slides[6];
    slide.dataset.title = "긴 문항의 줄바꿈과 가독성을 확인합니다. ".repeat(4);
    slide.querySelector("[data-poll]").textContent = JSON.stringify({
      type: "choice",
      options: Array.from(
        { length: 8 },
        (_, i) => i + "번 항목의 긴 설명을 확인하는 응답 보기입니다.",
      ),
    });
  });
  await key("h");
  await key("ArrowRight");
  await host.waitForTimeout(550);
  assert(
    await host.evaluate(() => {
      const root = document.querySelector(".active [data-results]");
      const top = document
        .querySelector(".active h2.t")
        .getBoundingClientRect().bottom;
      const bottom = document
        .querySelector(".live-status")
        .getBoundingClientRect().top;
      const firstTop = root.firstElementChild.getBoundingClientRect().top;
      root.scrollTop = root.scrollHeight;
      const last = root.lastElementChild.getBoundingClientRect();
      return (
        root.scrollTop > 0 &&
        firstTop > top &&
        last.bottom <= bottom &&
        last.bottom > top
      );
    }),
  );
  assert.equal(errors.length, 0);
  console.log("PASS classroom");
} finally {
  await browser.close();
}
