import Library from "./library";

export default function LibraryPage() {
  return (
    <>
      <p className="label">SOURCES</p>
      <h1>Source library</h1>
      <p className="intro">
        Record who gave permission, then upload their footage. Videos without a
        valid permission cannot be uploaded or clipped.
      </p>
      <Library />
    </>
  );
}
