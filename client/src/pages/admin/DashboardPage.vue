<script setup lang="ts">
import { RouterLink } from "vue-router";

import MaintenanceJobActions from "@/components/admin/MaintenanceJobActions.vue";
import AdminPageLayout from "@/components/layout/AdminPageLayout.vue";
import { usePermissions } from "@/composables/usePermissions";
import { FOCUS_RING_DEFAULT } from "@/constants/httpStatusColors";

const { isSuperuser } = usePermissions();

const linkClass =
  "inline-flex min-h-11 w-fit items-center rounded-lg bg-surface-card px-3 text-sm font-semibold text-surface-light outline-none hover:bg-surface-grid/50 focus-visible:ring-2";
</script>

<template>
  <AdminPageLayout title="admin" hub="tools" back-to="/tools">
    <div class="page-tool-actions mb-8 flex flex-col gap-4">
      <MaintenanceJobActions v-if="isSuperuser" mode="hub" />
      <nav class="flex flex-wrap gap-2" aria-label="admin destinations">
        <RouterLink to="/tools" :class="[linkClass, FOCUS_RING_DEFAULT]">tools</RouterLink>
        <RouterLink
          v-if="isSuperuser"
          to="/admin/users"
          :class="[linkClass, FOCUS_RING_DEFAULT]"
        >
          users
        </RouterLink>
        <RouterLink
          v-if="isSuperuser"
          to="/admin/page-catalogue"
          :class="[linkClass, FOCUS_RING_DEFAULT]"
        >
          catalogue
        </RouterLink>
      </nav>
    </div>
  </AdminPageLayout>
</template>
