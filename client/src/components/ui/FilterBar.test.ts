import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";

import FilterBar from "@/components/ui/FilterBar.vue";
import { FILTER_BAR_SEARCH_FILL_CLASS } from "@/constants/filterBar";

describe("FilterBar", () => {
  it("lets a non-collapsible search fill leftover row space", () => {
    const wrapper = mount(FilterBar, {
      props: {
        showSearch: true,
        collapsibleSearch: false,
        search: "",
      },
    });

    const search = wrapper.get(".flex-1");
    expect(search.classes()).toEqual(
      expect.arrayContaining(FILTER_BAR_SEARCH_FILL_CLASS.split(" ")),
    );
    wrapper.unmount();
  });
});
