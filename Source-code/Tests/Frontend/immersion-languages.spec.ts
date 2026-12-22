import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";

import * as api from "@/lib/api/immersion";
import { specialCharacters } from "@/lib/immersion/languages";
import StudyView from "@/views/immersion/StudyView.vue";

vi.mock("@/lib/api/immersion");

const base: api.SessionItem = {
  word_id: "w1", kind: "review", prompt: "house", pos: "noun", hint: null, answer: null,
  reading: null, example_sentence: null, audio_url: null, image_url: null,
};

async function open(languageCode: string | undefined) {
  vi.mocked(api.fetchSession).mockResolvedValue([{ ...base, language_code: languageCode }]);
  const view = mount(StudyView);
  await flushPromises();
  return view;
}

describe("language helpers", () => {
  beforeEach(() => vi.resetAllMocks());

  it("knows the extra letters for a language and nothing for others", () => {
    expect(specialCharacters("es")).toContain("ñ");
    expect(specialCharacters("fr")).toEqual([]);
    expect(specialCharacters(undefined)).toEqual([]);
  });

  it("shows accent buttons only for languages that have them", async () => {
    const spanish = await open("es");
    expect(spanish.findAll("form button[type=button]").map((b) => b.text())).toContain("ñ");
    const french = await open("fr");
    expect(french.findAll("form button[type=button]").map((b) => b.text())).not.toContain("ñ");
  });

  it("tags the answer box with the word's language", async () => {
    expect((await open("fr")).get("input").attributes("lang")).toBe("fr");
    expect((await open("es")).get("input").attributes("lang")).toBe("es");
  });
});
