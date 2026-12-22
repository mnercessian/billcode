// functions.exec test expression. It uses the real private journal and a fake app.
(async ({ source, journal, execCommand }) => {
  const from = { kind: "codex", uid: "10000000-0000-4000-8000-000000000001",
                 hostId: "fixture-local", threadId: "10000000-0000-4000-8000-000000000002",
                 workspace: "/fixture/source" };
  const to = { kind: "codex", uid: "10000000-0000-4000-8000-000000000003",
               hostId: "fixture-remote", threadId: "10000000-0000-4000-8000-000000000004",
               workspace: "/fixture/recipient" };
  const registry = { schema: "skydive.bridge.address-book/v1",
                     workstreamId: "10000000-0000-4000-8000-000000000005",
                     endpoints: { from, to } };
  const turnId = "10000000-0000-4000-8000-000000000006";
  const otherTurn = "10000000-0000-4000-8000-000000000007";
  let caller = from.threadId;
  let workspace = to.workspace;
  let sends = 0;
  let unclear = false;
  let replyTurn = turnId;
  let reply;
  const wrap = data => ({ isError: false, content: [{ text: JSON.stringify(data) }] });
  const mock = {
    exec_command: args => args.cmd === "printenv CODEX_THREAD_ID"
      ? { exit_code: 0, output: caller }
      : execCommand(args),
    mcp__codex_app__read_thread: ({ threadId, hostId, includeTurns }) => {
      const target = [from, to].find(a => a.threadId === threadId && a.hostId === hostId);
      if (!target) throw new Error("Test attempted an unknown endpoint");
      return wrap({
        thread: { kind: target.kind, id: threadId, hostId,
                  cwd: target === to ? workspace : target.workspace, status: { type: "idle" } },
        turns: includeTurns ? [{ id: replyTurn, status: "completed", completedAt: 1,
          items: [{ id: "fixture-reply", type: "agentMessage", phase: "final_answer", text: JSON.stringify(reply) }] }] : [],
      });
    },
    mcp__codex_app__send_message_to_thread: ({ threadId, hostId }) => {
      if (threadId !== to.threadId || hostId !== to.hostId) throw new Error("Unexpected mock route");
      sends++;
      return unclear ? { isError: true } : wrap({ threadId, turnId });
    },
  };
  const bridge = ((tools) => eval(source))(mock)({ registry, journal });
  function assert(condition, label) {
    if (!condition) throw new Error("Failed: " + label);
  }
  async function reject(operation, fragment) {
    try {
      await operation();
    } catch (error) {
      assert(error.message.includes(fragment), "unexpected failure " + error.message);
      return;
    }
    throw new Error("Expected failure: " + fragment);
  }
  const request = { from: "from", to: "to", kind: "coordination", payload: "Fixture only" };
  await reject(() => bridge.prepare({ ...request, to: "unknown" }), "Unknown endpoint");
  const { message } = await bridge.prepare(request);
  const send = () => bridge.dispatch(message.id, { authorizedMessageId: message.id });
  assert((await bridge.observe(message.id)).state === "prepared", "prepared stage");
  await reject(() => bridge.dispatch(message.id), "authorized message UID");
  caller = to.threadId;
  await reject(send, "calling session");
  caller = from.threadId;
  workspace = "/fixture/wrong";
  await reject(send, "Endpoint binding mismatch");
  workspace = to.workspace;
  const duplicate = await Promise.allSettled([send(), send()]);
  assert(duplicate.filter(result => result.status === "fulfilled").length === 1 &&
    sends === 1, "exclusive dispatch claim");
  reply = { schema: "skydive.bridge.reply/v1", messageId: otherTurn,
            endpointUid: to.uid, status: "picked-up", result: "Fixture done", route: "not-requested" };
  assert((await bridge.observe(message.id)).state === "accepted", "wrong message UID");
  reply = { ...reply, messageId: message.id, endpointUid: from.uid };
  assert((await bridge.observe(message.id)).state === "accepted", "wrong recipient UID");
  reply = { ...reply, endpointUid: to.uid };
  replyTurn = otherTurn;
  assert((await bridge.observe(message.id)).state === "accepted", "wrong native turn");
  replyTurn = turnId;
  const pickup = await bridge.observe(message.id);
  assert(pickup.state === "picked-up", "exact native receipt");
  replyTurn = otherTurn;
  assert((await bridge.observe(message.id)).replyId === pickup.replyId, "durable receipt");
  unclear = true;
  const second = (await bridge.prepare(request)).message;
  const sendSecond = () => bridge.dispatch(second.id, { authorizedMessageId: second.id });
  await reject(sendSecond, "outcome uncertain");
  assert((await bridge.observe(second.id)).state === "send-unknown", "uncertain send");
  await reject(sendSecond, "Cannot claim a new attempt");
  assert(sends === 2, "uncertain send never retried");
  return "PASS simulated app: address, permission selection, caller and workspace, concurrent claim, message/recipient/turn correlation, stored pickup, uncertain send";
})
