<script setup lang="ts">
import ToolPageWrapper from "@/components/layout/ToolPageWrapper.vue";
import PasswordGeneratorPanel from "@/components/tools/PasswordGeneratorPanel.vue";
</script>

<template>
  <ToolPageWrapper
    title="password generator"
    slug="password-generator"
    description="Generate strong, customizable passwords locally in your browser."
    width="md"
  >
    <PasswordGeneratorPanel />
  </ToolPageWrapper>
</template>
