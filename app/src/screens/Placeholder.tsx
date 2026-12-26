/** A tab that exists in the navigation but has no content yet. */
export function Placeholder({ title, text }: { title: string; text: string }) {
  return (
    <main className="screen">
      <h1>{title}</h1>
      <p className="card empty mute">{text}</p>
    </main>
  );
}
