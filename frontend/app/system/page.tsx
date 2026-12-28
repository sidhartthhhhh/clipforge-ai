import { apiBase } from "../../lib/api";
import Status from "../status";

export default function System() {
  return (
    <>
      <p className="label">OPERATIONS</p>
      <h1>System status</h1>

      <p className="intro">
        Live infrastructure signals. Detailed status requires an authenticated
        staff session.
      </p>

      <div className="toolbar">
        <a
          className="button"
          href={`${apiBase}/accounts/login/`}
          target="_blank"
          rel="noopener noreferrer"
        >
          Staff sign in
        </a>

        <a
          className="button"
          href={`${apiBase}/api/docs/`}
          target="_blank"
          rel="noopener noreferrer"
        >
          API documentation
        </a>
      </div>

      <Status detailed />
    </>
  );
}
