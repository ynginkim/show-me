import qr from "qrcode-generator";
const headers = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization,content-type",
  "Cache-Control": "no-store",
  "X-Content-Type-Options": "nosniff",
};
function check(ok, status = 400) {
  if (!ok) throw status;
}
function clean(x, max) {
  check(
    typeof x === "string" &&
      x.length <= max &&
      !/[\p{Cc}\u202a-\u202e\u2066-\u2069]/u.test(x) &&
      x.trim(),
  );
  return x.normalize("NFC").trim();
}
function validate({
  number,
  title,
  body,
  type,
  options,
  answer,
  before,
  academic,
}) {
  check(Number.isInteger(number) && number > 0 && number <= 2000);
  const slide = {
    number,
    title: clean(title, 160),
    body: body ? clean(body, 1000) : "",
  };
  if (academic) {
    check(
      Number.isInteger(academic.total) &&
        academic.total >= number &&
        academic.total <= 2000,
    );
    slide.academic = {
      total: academic.total,
      unit: academic.unit ? clean(academic.unit, 160) : "",
      openTitle: academic.openTitle
        ? clean(academic.openTitle, 160)
        : undefined,
    };
  }
  if (!type) return slide;
  check(
    ["choice", "quiz", "word", "questions", "scale", "reaction"].includes(type),
  );
  slide.type = type;
  if (!["word", "questions"].includes(type)) {
    check(Array.isArray(options) && options.length >= 2 && options.length <= 8);
    slide.options = options.map((x) => clean(x, 60));
    check(new Set(slide.options).size === options.length);
    if (type === "quiz") {
      check(Number.isInteger(answer) && answer >= 0 && answer < options.length);
      slide.answer = answer;
    }
    if (before !== undefined) {
      check(Number.isInteger(before) && before > 0 && before < number);
      slide.before = before;
    }
  }
  return slide;
}
function tally(slide, votes) {
  const ballots = votes.filter((v) => !v.target);
  const result = { count: ballots.length };
  if (slide.options) {
    result.counts = slide.options.map(
      (_, i) => ballots.filter((v) => v.value === String(i)).length,
    );
    if (slide.answer !== undefined) result.answer = slide.answer;
  } else if (slide.type === "questions") {
    const scores = new Map();
    for (const v of votes)
      if (v.target) scores.set(v.target, (scores.get(v.target) || 0) + 1);
    result.items = ballots
      .map((v) => ({
        id: v.id,
        text: v.value,
        n: scores.get(String(v.id)) || 0,
      }))
      .sort((a, b) => b.n - a.n);
  } else {
    const words = new Map();
    for (const v of ballots) words.set(v.value, (words.get(v.value) || 0) + 1);
    result.items = Array.from(words, ([text, n]) => ({ text, n })).sort(
      (a, b) => b.n - a.n,
    );
  }
  return result;
}
// Only a verifier for the randomly generated presenter credential belongs in D1.
async function verifier(secret) {
  const hash = await crypto.subtle.digest(
    "SHA-256",
    new TextEncoder().encode(secret),
  );
  return (
    "sha256:" +
    Array.from(new Uint8Array(hash), (byte) =>
      byte.toString(16).padStart(2, "0"),
    ).join("")
  );
}
async function run(req, env) {
  if (req.method === "OPTIONS")
    return new Response(null, {
      headers: { ...headers, "Access-Control-Allow-Methods": "GET, POST" },
    });
  const url = new URL(req.url);
  const id = url.pathname.split("/")[2];
  const auth = req.headers.get("Authorization");
  const sql = (query, ...args) => env.DB.prepare(query).bind(...args);
  if (url.pathname === "/api/new") {
    check(
      req.method === "POST" &&
        env.CREATE_KEY &&
        auth === "Bearer " + env.CREATE_KEY,
      403,
    );
    const room = { id: crypto.randomUUID(), secret: crypto.randomUUID() };
    await sql(
      "INSERT INTO rooms(id,secret) VALUES(?,?)",
      room.id,
      await verifier(room.secret),
    ).run();
    return room;
  }
  check(/^\/api\/[a-f0-9-]{36}$/.test(url.pathname), 404);
  const row = await sql("SELECT * FROM rooms WHERE id=?", id).first();
  check(row, 404);
  const host =
    auth?.startsWith("Bearer ") &&
    (await verifier(auth.slice(7))) === row.secret;
  if (auth?.startsWith("Bearer ")) check(host, 403);
  const state = JSON.parse(row.state);
  let revision = row.revision;
  const person = auth?.match(/^Guest ([a-f0-9-]{36})$/)?.[1];
  const load = async (round) =>
    (
      await sql(
        "SELECT rowid AS id, person,target,value FROM votes WHERE room=? AND round=?",
        id,
        round,
      ).all()
    ).results;
  let slide = state.slides[state.current];
  if (req.method === "POST") {
    check(Number(req.headers.get("content-length") ?? Infinity) <= 16384, 413);
    const data = await req.json().catch(() => null);
    check(data && typeof data === "object");
    check(!state.ended, 409);
    check(data.revision === revision, 409);
    if (data.action === "vote") {
      check(person && slide?.round && !slide.closed, 403);
      let value,
        target = "";
      if (data.target !== undefined) {
        check(slide.type === "questions" && Number.isSafeInteger(data.target));
        target = String(data.target);
        check(
          await sql(
            "SELECT 1 FROM votes WHERE room=? AND round=? AND rowid=? AND target='' AND person<>?",
            id,
            slide.round,
            data.target,
            person,
          ).first(),
        );
        value = "+";
      } else if (slide.options) {
        check(Number.isInteger(data.value) && slide.options[data.value]);
        value = String(data.value);
      } else value = clean(data.value, slide.type === "word" ? 24 : 150);
      const r = await sql(
        "INSERT OR IGNORE INTO votes SELECT id,?,?,?,? FROM rooms WHERE id=? AND revision=?",
        slide.round,
        person,
        target,
        value,
        id,
        revision,
      ).run();
      check(r.meta.changes, 409);
      return { saved: true };
    }
    check(host, 403);
    if (data.action === "show") {
      const page = validate(data.slide);
      state.current = page.number;
      slide = state.slides[page.number] ??= {
        ...page,
        ...(page.type ? { round: crypto.randomUUID() } : {}),
        history: [],
      };
      check(JSON.stringify(validate(slide)) === JSON.stringify(page), 409);
    } else if (data.action === "end") state.ended = true;
    else {
      check(slide?.round);
      if (data.action === "close") slide.closed = true;
      else if (data.action === "reset") {
        slide.history.push(slide.round);
        slide.round = crypto.randomUUID();
        slide.closed = false;
      } else throw 400;
    }
    const r = await sql(
      "UPDATE rooms SET state=?, revision=revision+1 WHERE id=? AND revision=?",
      JSON.stringify(state),
      id,
      revision,
    ).run();
    check(r.meta.changes, 409);
    revision++;
  }
  if (state.ended) {
    if (!host) return { ended: true };
    const report = [];
    const all = (
      await sql(
        "SELECT rowid AS id,round,target,value FROM votes WHERE room=?",
        id,
      ).all()
    ).results;
    for (const page of Object.values(state.slides))
      if (page.round) {
        const rounds = [...page.history, page.round].map((round) =>
          tally(
            page,
            all.filter((v) => v.round === round),
          ),
        );
        report.push({
          number: page.number,
          title: page.title,
          type: page.type,
          options: page.options,
          before: page.before,
          rounds,
        });
      }
    return { ended: true, report };
  }
  if (url.searchParams.has("qr")) {
    const code = qr(0, "M");
    code.addData(url.origin + "/?room=" + id);
    code.make();
    return new Response(code.createSvgTag(6), {
      headers: { ...headers, "Content-Type": "image/svg+xml" },
    });
  }
  if (!slide) return { revision };
  const { number, title, body, type, options, closed } = slide;
  const view = {
    revision,
    number,
    title,
    body,
    type,
    options,
    closed,
    academic: slide.academic,
  };
  if (type) {
    const votes = await load(slide.round);
    const result = tally(slide, votes);
    view.count = result.count;
    if (type === "questions")
      view.own = votes.find((v) => v.person === person && !v.target)?.id;
    view.mine = votes.filter((v) => v.person === person).map((v) => v.target);
    if (closed || type === "questions") view.result = result;
    const prior = state.slides[slide.before];
    if (
      closed &&
      prior?.closed &&
      JSON.stringify(prior.options) === JSON.stringify(options)
    )
      view.prior = tally(prior, await load(prior.round)).counts;
  }
  return view;
}
export default {
  async fetch(req, env) {
    try {
      const data = await run(req, env);
      return data instanceof Response ? data : Response.json(data, { headers });
    } catch (e) {
      return new Response("Request failed", {
        status: typeof e === "number" ? e : 500,
        headers,
      });
    }
  },
};
