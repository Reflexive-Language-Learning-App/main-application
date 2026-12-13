import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";

import * as identityApi from "@/lib/api/identity";
import { useAuthStore } from "@/store/auth";
import AccountProfileView from "../../Frontend/src/views/settings/AccountProfileView.vue";

describe("AccountProfileView", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.restoreAllMocks();
  });

  it("shows Unverified badge and resends verification email when unverified", async () => {
    const auth = useAuthStore();
    auth.status = "authenticated";
    auth.email = "learner@example.com";

    vi.spyOn(identityApi, "getMe").mockResolvedValue({
      id: "u1",
      email: "learner@example.com",
      is_verified: false,
    });
    const resendSpy = vi.spyOn(identityApi, "requestVerifyEmail").mockResolvedValue();

    const wrapper = mount(AccountProfileView);
    await flushPromises();

    expect(wrapper.text()).toContain("Unverified");
    const resendBtn = wrapper
      .findAll("button")
      .find((btn) => btn.text().includes("Resend verification email"));
    expect(resendBtn).toBeDefined();
    await resendBtn!.trigger("click");
    await flushPromises();

    expect(resendSpy).toHaveBeenCalledWith("learner@example.com");
    expect(wrapper.text()).toContain("Verification link sent.");
  });

  it("shows Verified badge and hides resend button when verified", async () => {
    const auth = useAuthStore();
    auth.status = "authenticated";
    auth.email = "learner@example.com";

    vi.spyOn(identityApi, "getMe").mockResolvedValue({
      id: "u1",
      email: "learner@example.com",
      is_verified: true,
    });

    const wrapper = mount(AccountProfileView);
    await flushPromises();

    expect(wrapper.text()).toContain("Verified");
    expect(wrapper.text()).not.toContain("Resend verification email");
  });
});
