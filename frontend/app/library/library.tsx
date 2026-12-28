"use client";
import { type FormEvent } from "react";
import {
  explain,
  send,
  type Creator,
  type Permission,
  type Source,
} from "../../lib/api";
import { useAction } from "../../lib/use-action";
import { useResource } from "../../lib/use-resource";
import Notice from "../notice";

export default function Library() {
  const creators = useResource<Creator>("/api/v1/creators/", 30000);
  const permissions = useResource<Permission>("/api/v1/permissions/", 30000);
  const sources = useResource<Source>("/api/v1/sources/");
  const creator = useAction(creators.refresh);
  const permission = useAction(permissions.refresh);
  const upload = useAction(sources.refresh);
  const change = useAction(() =>
    Promise.all([permissions.refresh(), sources.refresh()]),
  );
  const usable = permissions.items?.filter((p) => !p.denial_reason) ?? [];

  const addCreator = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    const body = Object.fromEntries(new FormData(form));
    if (await creator.run(() => send("POST", "/api/v1/creators/", body)))
      form.reset();
  };
  const addPermission = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    const expires = data.get("expires_at");
    const body = {
      ...Object.fromEntries(data),
      allows_derivatives: data.has("allows_derivatives"),
      allows_commercial_use: data.has("allows_commercial_use"),
      expires_at: expires
        ? new Date(`${expires}T23:59:59`).toISOString()
        : null,
    };
    if (await permission.run(() => send("POST", "/api/v1/permissions/", body)))
      form.reset();
  };
  const addSource = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    if (await upload.run(() => send("POST", "/api/v1/sources/", data)))
      form.reset();
  };
  const revoke = (item: Permission) => {
    const reason = window.prompt(
      `Why is ${item.creator_name}'s permission being revoked? This cannot be undone.`,
    );
    if (reason?.trim())
      change.run(() =>
        send("POST", `/api/v1/permissions/${item.id}/revoke/`, { reason }),
      );
  };
  const remove = (item: Source) => {
    if (window.confirm(`Permanently delete "${item.title}"?`))
      change.run(() => send("DELETE", `/api/v1/sources/${item.id}/`));
  };

  return (
    <>
      <Notice error={creators.error || permissions.error || sources.error} />
      <div className="columns">
        <form className="panel form" onSubmit={addCreator}>
          <h2>1. Add a creator</h2>
          <label>
            Name
            <input name="name" required maxLength={200} />
          </label>
          <label>
            Channel link (optional)
            <input name="channel_url" type="url" />
          </label>
          <Notice error={creator.error} />
          <button className="primary" disabled={creator.busy}>
            Add creator
          </button>
        </form>

        <form className="panel form" onSubmit={addPermission}>
          <h2>2. Record permission</h2>
          <label>
            Creator
            <select name="creator" required defaultValue="">
              <option value="" disabled>
                Choose a creator
              </option>
              {creators.items?.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            Rights holder
            <input name="rights_holder" required maxLength={200} />
          </label>
          <label>
            Evidence (contract, email or licence link)
            <textarea name="evidence" required maxLength={4000} rows={3} />
          </label>
          <label>
            Credit line (optional)
            <input name="attribution" maxLength={500} />
          </label>
          <label>
            Expires (optional)
            <input name="expires_at" type="date" />
          </label>
          <label className="check">
            <input name="allows_derivatives" type="checkbox" required /> Edited
            clips are allowed
          </label>
          <label className="check">
            <input name="allows_commercial_use" type="checkbox" /> Commercial
            use is allowed
          </label>
          <Notice error={permission.error} />
          <button className="primary" disabled={permission.busy}>
            Save permission
          </button>
        </form>

        <form className="panel form" onSubmit={addSource}>
          <h2>3. Upload a video</h2>
          <label>
            Permission
            <select name="permission" required defaultValue="">
              <option value="" disabled>
                Choose a permission
              </option>
              {usable.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.creator_name}: {item.evidence.slice(0, 40)}
                </option>
              ))}
            </select>
          </label>
          <label>
            Title
            <input name="title" required maxLength={200} />
          </label>
          <label>
            Video file
            <input
              name="file"
              type="file"
              required
              accept=".mp4,.m4v,.mov,.mkv,.webm"
            />
          </label>
          <Notice error={upload.error} />
          <button className="primary" disabled={upload.busy}>
            {upload.busy ? "Uploading…" : "Upload"}
          </button>
        </form>
      </div>

      <Notice error={change.error} />
      <section className="panel">
        <h2>Videos</h2>
        {sources.items?.length === 0 && <p>No videos uploaded yet.</p>}
        <ul className="rows">
          {sources.items?.map((item) => (
            <li key={item.id}>
              <div>
                <strong>{item.title}</strong>
                <p>
                  {item.creator_name}
                  {item.duration !== null &&
                    ` · ${item.duration.toFixed(1)} s · ${item.width}×${item.height}`}
                </p>
                {(item.rejection_reason || item.denial_reason) && (
                  <p className="error">
                    {explain(item.rejection_reason || item.denial_reason)}
                  </p>
                )}
              </div>
              <span className="badge">{item.status}</span>
              <button onClick={() => remove(item)} disabled={change.busy}>
                Delete
              </button>
            </li>
          ))}
        </ul>
      </section>

      <section className="panel">
        <h2>Permissions</h2>
        {permissions.items?.length === 0 && <p>No permissions recorded yet.</p>}
        <ul className="rows">
          {permissions.items?.map((item) => (
            <li key={item.id}>
              <div>
                <strong>{item.creator_name}</strong>
                <p>{item.evidence}</p>
              </div>
              <span className="badge">
                {item.denial_reason ? explain(item.denial_reason) : "ACTIVE"}
              </span>
              {item.denial_reason !== "permission_revoked" && (
                <button onClick={() => revoke(item)} disabled={change.busy}>
                  Revoke
                </button>
              )}
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}
