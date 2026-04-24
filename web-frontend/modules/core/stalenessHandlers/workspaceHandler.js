export class WorkspaceChangeHandler {
  scopeType = 'workspace'

  constructor() {
    this.versions = new Map()
    this._lastCheckedId = null
    this._seedingId = null
  }

  getCheckPayload(store) {
    this._seedingId = null
    const workspace = store.getters['workspace/getSelected']
    if (!workspace || !workspace.id) return null
    const lastVersion = this.versions.get(workspace.id) ?? 0
    this._lastCheckedId = workspace.id
    if (!this.versions.has(workspace.id)) {
      this._seedingId = workspace.id
    }
    return { workspace_id: workspace.id, last_version: lastVersion }
  }

  _getSelectedId(store) {
    const workspace = store.getters['workspace/getSelected']
    return workspace ? workspace.id : null
  }

  handleStale(store, data) {
    const wsId = this._getSelectedId(store)
    if (!wsId || wsId !== this._lastCheckedId) return

    this.versions.set(wsId, data.version ?? 0)

    if (wsId === this._seedingId) {
      this._seedingId = null
      store.dispatch('toast/setWorkspaceStale', false)
      return
    }

    store.dispatch('toast/setWorkspaceStale', true)
  }

  handleNotStale(store, data) {
    const wsId = this._getSelectedId(store)
    if (!wsId || wsId !== this._lastCheckedId) return
    this._seedingId = null
    this.versions.set(wsId, data.version ?? 0)
    store.dispatch('toast/setWorkspaceStale', false)
  }

  reset() {
    this.versions = new Map()
    this._lastCheckedId = null
    this._seedingId = null
  }

  async handleRecover(store) {
    const wsId = this._getSelectedId(store)
    try {
      await store.dispatch('application/fetchAll')
      if (wsId) {
        await store.dispatch('workspace/selectById', wsId)
      }
    } catch {
      window.location.reload()
      return
    }
    store.dispatch('toast/setWorkspaceStale', false)
  }
}
