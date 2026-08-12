import { render, screen } from "@testing-library/react";
import { App } from "./App";

describe("AstraArena console", () => {
  it("shows a safe demo login", () => {
    render(<App />);
    expect(
      screen.getByRole("heading", { name: /understand every match.*protect every player journey/i }),
    ).toBeInTheDocument();
    expect(screen.getByDisplayValue("admin@astra-arena.local")).toBeInTheDocument();
    expect(screen.getByText(/synthetic environment/i)).toBeInTheDocument();
  });
});
