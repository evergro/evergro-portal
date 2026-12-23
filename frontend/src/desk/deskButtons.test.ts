// Desk calls `.finally` on whatever a form button's action returns when it has a `.then`. frappe.call returns a jQuery
// promise, which has no `.finally`, so returning it is a JavaScript error on every click.
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'

type Action = () => unknown

function getButtons(file: string, doc: Record<string, unknown>) {
  const buttons: Record<string, Action> = {}
  const jqueryPromise = { then: () => jqueryPromise }
  let refresh: (frm: unknown) => void = () => {}
  const frappe = {
    ui: { form: { on: (_: string, events: { refresh: typeof refresh }) => (refresh = events.refresh) } },
    call: () => jqueryPromise,
    user: { has_role: () => true },
  }
  const source = readFileSync(resolve(__dirname, '../../../portal/public/js', file), 'utf8')
  new Function('frappe', '__', source)(frappe, (text: string) => text)
  refresh({
    doc,
    is_new: () => false,
    is_dirty: () => false,
    set_intro: () => {},
    set_df_property: () => {},
    remove_custom_button: () => {},
    fields_dict: {},
    add_custom_button: (label: string, action: Action) => (buttons[label] = action),
  })
  return buttons
}

describe('Desk form buttons', () => {
  it.each([
    ['subscription.js', { custom_create_service_visits: 1, status: 'Active' }, 'Create visits now'],
    ['address.js', { custom_lawn_verified: 1, links: [{ link_doctype: 'Lead', link_name: 'LD-1' }] }, 'Make customer'],
  ])('%s does not hand Desk a jQuery promise', (file, doc, label) => {
    const result = getButtons(file, doc)[label]()
    expect(result).toBeUndefined()
  })

  it('offers no visits on a cancelled plan', () => {
    const buttons = getButtons('subscription.js', { custom_create_service_visits: 1, status: 'Cancelled' })
    expect(buttons['Create visits now']).toBeUndefined()
  })
})
