import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import AuthForm from "./AuthForm";

function stubFetch(body: unknown, status: number) {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.resolve(new Response(JSON.stringify(body), { status }))),
  );
}

function fillAndSubmit() {
  fireEvent.change(screen.getByLabelText("Email"), { target: { value: "a@b.com" } });
  fireEvent.change(screen.getByLabelText("Password"), { target: { value: "some-password-1" } });
  fireEvent.click(screen.getByRole("button", { name: "Log in" }));
}

describe("AuthForm", () => {
  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
  });

  it("shows the server's message when login fails", async () => {
    stubFetch({ detail: "Invalid email or password" }, 401);
    render(<AuthForm onLoggedIn={vi.fn()} />);

    fillAndSubmit();

    expect(await screen.findByText("Invalid email or password")).toBeInTheDocument();
  });

  it("passes the token on after a successful login", async () => {
    stubFetch({ access_token: "tok123", token_type: "bearer" }, 200);
    const onLoggedIn = vi.fn();
    render(<AuthForm onLoggedIn={onLoggedIn} />);

    fillAndSubmit();

    await waitFor(() => expect(onLoggedIn).toHaveBeenCalledWith("tok123"));
  });
});