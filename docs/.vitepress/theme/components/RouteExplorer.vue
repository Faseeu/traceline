<script setup lang="ts">
import { computed, ref } from 'vue'

type Hop = {
  node: string
  /** Edge used to arrive at this node; omitted for the starting node. */
  edge?: string
  relation?: string
  /** True when an undirected search walked this edge against its direction. */
  reversed?: boolean
}

type Trace = {
  id: string
  title: string
  kicker: string
  description: string
  disabled?: string
  hopCount: number
  cost: string
  hops: Hop[]
}

const traces: Trace[] = [
  {
    id: 'account',
    title: 'Trace the account',
    kicker: 'Ownership + payments',
    description:
      'The cheapest route follows recorded ownership and payment links. Disable ShellCorp and rerun to compare the burner-phone route.',
    hopCount: 2,
    cost: '2.361',
    hops: [
      { node: 'Viktor' },
      { node: 'ShellCorp', edge: 'e1', relation: 'OWNS' },
      { node: 'Account99', edge: 'e2', relation: 'PAID' }
    ]
  },
  {
    id: 'transfer',
    title: 'Isolate Wire Transfer 0412',
    kicker: 'What-if · transaction',
    description:
      'With Zurich Branch disabled, the shared-branch route disappears and the direct wire transfer link becomes the route to inspect.',
    disabled: 'Zurich Branch',
    hopCount: 2,
    cost: '2.500',
    hops: [
      { node: 'Account12' },
      {
        node: 'Wire Transfer 0412',
        edge: 'e68',
        relation: 'DEBITED',
        reversed: true
      },
      { node: 'Account99', edge: 'e69', relation: 'CREDITED' }
    ]
  },
  {
    id: 'registry',
    title: 'Follow the registry link',
    kicker: 'Company network',
    description:
      'Two companies share a registry record, which connects ShellCorp to an account it does not pay directly.',
    hopCount: 3,
    cost: '4.028',
    hops: [
      { node: 'ShellCorp' },
      { node: 'Cyprus Registry', edge: 'e53', relation: 'REGISTERED_AT' },
      {
        node: 'Caldera Imports',
        edge: 'e54',
        relation: 'REGISTERED_AT',
        reversed: true
      },
      { node: 'Account07', edge: 'e55', relation: 'PAID' }
    ]
  },
  {
    id: 'travel',
    title: 'Check shared travel',
    kicker: 'Travel record',
    description:
      'A flight record is the shortest link between two people in the demo graph. The edge direction belongs to the record, not the person.',
    hopCount: 2,
    cost: '3.095',
    hops: [
      { node: 'Viktor' },
      { node: 'Flight LX-208', edge: 'e81', relation: 'TOOK' },
      { node: 'Oskar Weiss', edge: 'e82', relation: 'TOOK', reversed: true }
    ]
  },
  {
    id: 'shipment',
    title: 'Follow the shipment',
    kicker: 'Supply chain',
    description:
      'The longest guided route crosses four hops from a person to a logistics company, ending on an ownership edge walked in reverse.',
    hopCount: 4,
    cost: '4.649',
    hops: [
      { node: 'Gregor Anand' },
      { node: 'Alder Import Export', edge: 'e40', relation: 'OWNS' },
      { node: 'Shipment 2290', edge: 'e41', relation: 'SENT' },
      {
        node: 'Rotterdam Warehouse',
        edge: 'e42',
        relation: 'ARRIVED_AT'
      },
      {
        node: 'Northgate Logistics',
        edge: 'e28',
        relation: 'OWNS',
        reversed: true
      }
    ]
  }
]

const activeId = ref(traces[0].id)
const active = computed(
  () => traces.find((trace) => trace.id === activeId.value) ?? traces[0]
)
</script>

<template>
  <div class="trace-explorer">
    <div class="trace-tabs" role="tablist" aria-label="Guided demo traces">
      <button
        v-for="trace in traces"
        :key="trace.id"
        type="button"
        role="tab"
        class="trace-tab"
        :class="{ 'is-active': trace.id === activeId }"
        :aria-selected="trace.id === activeId"
        @click="activeId = trace.id"
      >
        {{ trace.title }}
      </button>
    </div>

    <div class="trace-panel" role="tabpanel">
      <div class="trace-meta">
        <span class="trace-kicker">{{ active.kicker }}</span>
        <span class="trace-facts">
          {{ active.hopCount }} hops · cost {{ active.cost }}
        </span>
      </div>

      <p class="trace-description">{{ active.description }}</p>

      <div v-if="active.disabled" class="trace-disabled">
        <span class="trace-disabled-dot" aria-hidden="true"></span>
        Disabled for this search: <strong>{{ active.disabled }}</strong>
      </div>

      <ol class="trace-chain">
        <li v-for="hop in active.hops" :key="hop.node" class="trace-hop">
          <span v-if="hop.edge" class="trace-arrow">
            <span class="trace-arrow-glyph" aria-hidden="true">↓</span>
            <span class="trace-relation">
              <span v-if="hop.reversed" class="trace-reverse" title="Traversed against the edge direction in undirected mode">↺</span>
              {{ hop.relation }}
            </span>
            <span class="trace-line" aria-hidden="true"></span>
            <code class="trace-edge">{{ hop.edge }}</code>
          </span>
          <span class="trace-node">{{ hop.node }}</span>
        </li>
      </ol>

      <p class="trace-footnote">
        Local uniform-cost search over the bundled graph. No API key is used.
        Hover a ↺ marker to see where the search walked an edge backwards.
      </p>
    </div>
  </div>
</template>

<style scoped>
.trace-explorer {
  margin: 28px 0;
  border: 1px solid var(--vp-c-divider);
  border-radius: 14px;
  background: var(--vp-c-bg-alt);
  overflow: hidden;
}

.trace-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding: 12px;
  border-bottom: 1px solid var(--vp-c-divider);
  background: var(--vp-c-bg-soft);
}

.trace-tab {
  border: 1px solid transparent;
  border-radius: 999px;
  padding: 7px 13px;
  font-size: 0.79rem;
  font-weight: 550;
  color: var(--vp-c-text-2);
  background: transparent;
  cursor: pointer;
  transition: color 0.15s ease, background 0.15s ease, border-color 0.15s ease;
}

.trace-tab:hover {
  color: var(--vp-c-text-1);
  border-color: var(--vp-c-divider);
}

.trace-tab.is-active {
  color: var(--vp-c-brand-1);
  background: var(--vp-c-brand-soft);
  border-color: var(--vp-c-brand-2);
}

.trace-panel {
  padding: 20px 22px 18px;
}

.trace-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
}

.trace-kicker {
  font-family: var(--vp-font-family-mono);
  font-size: 0.68rem;
  letter-spacing: 0.13em;
  text-transform: uppercase;
  color: var(--vp-c-brand-1);
}

.trace-facts {
  font-family: var(--vp-font-family-mono);
  font-size: 0.72rem;
  color: var(--vp-c-text-3);
}

.trace-description {
  margin: 10px 0 0;
  font-size: 0.92rem;
  color: var(--vp-c-text-2);
  line-height: 1.65;
}

.trace-disabled {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 12px;
  padding: 8px 12px;
  border-radius: 8px;
  background: var(--tl-amber-soft, rgba(180, 83, 9, 0.1));
  font-size: 0.84rem;
  color: var(--vp-c-text-2);
}

.trace-disabled-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--tl-amber, #b45309);
}

.trace-chain {
  display: flex;
  flex-direction: column;
  gap: 0;
  list-style: none;
  margin: 20px 0 0;
  padding: 0;
}

.trace-hop {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0;
}

.trace-arrow-glyph {
  display: none;
  color: var(--vp-c-text-3);
  font-size: 0.72rem;
}

.trace-node {
  display: inline-block;
  padding: 6px 12px;
  border: 1px solid var(--vp-c-divider);
  border-radius: 8px;
  background: var(--vp-c-bg);
  font-family: var(--vp-font-family-mono);
  font-size: 0.8rem;
  color: var(--vp-c-text-1);
}

.trace-hop:first-child .trace-node {
  border-color: var(--vp-c-brand-2);
}

.trace-hop:last-child .trace-node {
  border-color: var(--tl-amber, #b45309);
}

.trace-arrow {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 34px;
  padding-left: 14px;
}

@media (max-width: 639px) {
  .trace-arrow-glyph {
    display: inline;
  }

  .trace-arrow {
    gap: 8px;
  }

  .trace-hop + .trace-hop .trace-arrow {
    margin-top: 2px;
  }
}

.trace-relation {
  font-family: var(--vp-font-family-mono);
  font-size: 0.68rem;
  letter-spacing: 0.05em;
  color: var(--vp-c-text-3);
}

.trace-reverse {
  color: var(--tl-amber, #b45309);
}

.trace-line {
  width: 22px;
  height: 1px;
  background: linear-gradient(90deg, var(--vp-c-brand-2), transparent);
}

.trace-edge {
  padding: 1px 6px;
  border-radius: 4px;
  background: var(--vp-c-brand-soft);
  color: var(--vp-c-brand-1);
  font-size: 0.7rem;
}

.trace-footnote {
  margin: 18px 0 0;
  padding-top: 14px;
  border-top: 1px dashed var(--vp-c-divider);
  font-size: 0.78rem;
  color: var(--vp-c-text-3);
}

@media (min-width: 640px) {
  .trace-chain {
    flex-direction: row;
    flex-wrap: wrap;
    align-items: center;
    gap: 4px;
  }

  .trace-hop {
    flex-direction: row;
    align-items: center;
  }

  .trace-arrow {
    margin: 0 6px;
    padding-left: 0;
    min-height: 0;
  }
}
</style>
