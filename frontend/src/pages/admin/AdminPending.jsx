import {
  Construction
} from "lucide-react";

export default function AdminPending({
  title
}) {

  return (

    <section className="dg-panel dg-pending">

      <Construction
        size={48}
        color="#65cbbb"
      />

      <h1>{title}</h1>

      <p>
        This module will be connected
        in the next development stage.
      </p>

    </section>
  );
}