export class StalenessRegistry {
  constructor() {
    this.handlers = {}
  }

  register(handler) {
    this.handlers[handler.scopeType] = handler
  }

  getCheckPayloads(store) {
    return Object.values(this.handlers)
      .map((h) => {
        const payload = h.getCheckPayload(store)
        if (!payload) return null
        return { ...payload, scope: h.scopeType }
      })
      .filter(Boolean)
  }

  handleStale(store, scopeType, data) {
    const handler = this.handlers[scopeType]
    if (handler && handler.handleStale) {
      handler.handleStale(store, data)
    }
  }

  handleNotStale(store, scopeType, data) {
    const handler = this.handlers[scopeType]
    if (handler && handler.handleNotStale) {
      handler.handleNotStale(store, data)
    }
  }

  handleRecover(store, scopeType) {
    const handler = this.handlers[scopeType]
    if (handler) {
      handler.handleRecover(store)
    }
  }

  reset() {
    for (const handler of Object.values(this.handlers)) {
      if (handler.reset) {
        handler.reset()
      }
    }
  }
}

export const stalenessRegistry = new StalenessRegistry()
