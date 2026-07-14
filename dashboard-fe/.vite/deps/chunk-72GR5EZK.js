import {
  BaseRootRoute,
  BaseRoute,
  BaseRouteApi,
  DEV_STYLES_ATTR,
  RouterCore,
  TSR_DEFERRED_PROMISE,
  appendUniqueUserTags,
  createControlledPromise,
  createNonReactiveMutableStore,
  createNonReactiveReadonlyStore,
  deepEqual,
  defer,
  escapeHtml,
  exactPathTest,
  functionalUpdate,
  getAssetCrossOrigin,
  getElementScrollRestorationEntry,
  getLocationChangeInfo,
  getScriptPreloadAttrs,
  hasKeys,
  invariant,
  isDangerousProtocol,
  isModuleNotFoundError,
  isNotFound,
  isRedirect,
  isServer,
  notFound,
  preloadWarning,
  removeTrailingSlash,
  replaceEqualDeep,
  resolveManifestCssLink,
  rootRouteId,
  setupScrollRestoration,
  trimPathRight
} from "./chunk-55UYRR63.js";
import {
  require_react_dom
} from "./chunk-3TRGGMV3.js";
import {
  require_jsx_runtime
} from "./chunk-ZB6GV7KT.js";
import {
  require_react
} from "./chunk-SLLED36W.js";
import {
  __commonJS,
  __toESM
} from "./chunk-WOOG5QLI.js";

// node_modules/use-sync-external-store/cjs/use-sync-external-store-shim.development.js
var require_use_sync_external_store_shim_development = __commonJS({
  "node_modules/use-sync-external-store/cjs/use-sync-external-store-shim.development.js"(exports) {
    "use strict";
    (function() {
      function is(x, y) {
        return x === y && (0 !== x || 1 / x === 1 / y) || x !== x && y !== y;
      }
      function useSyncExternalStore$2(subscribe2, getSnapshot) {
        didWarnOld18Alpha || void 0 === React3.startTransition || (didWarnOld18Alpha = true, console.error(
          "You are using an outdated, pre-release alpha of React 18 that does not support useSyncExternalStore. The use-sync-external-store shim will not work correctly. Upgrade to a newer pre-release."
        ));
        var value = getSnapshot();
        if (!didWarnUncachedGetSnapshot) {
          var cachedValue = getSnapshot();
          objectIs(value, cachedValue) || (console.error(
            "The result of getSnapshot should be cached to avoid an infinite loop"
          ), didWarnUncachedGetSnapshot = true);
        }
        cachedValue = useState6({
          inst: { value, getSnapshot }
        });
        var inst = cachedValue[0].inst, forceUpdate = cachedValue[1];
        useLayoutEffect3(
          function() {
            inst.value = value;
            inst.getSnapshot = getSnapshot;
            checkIfSnapshotChanged(inst) && forceUpdate({ inst });
          },
          [subscribe2, value, getSnapshot]
        );
        useEffect7(
          function() {
            checkIfSnapshotChanged(inst) && forceUpdate({ inst });
            return subscribe2(function() {
              checkIfSnapshotChanged(inst) && forceUpdate({ inst });
            });
          },
          [subscribe2]
        );
        useDebugValue(value);
        return value;
      }
      function checkIfSnapshotChanged(inst) {
        var latestGetSnapshot = inst.getSnapshot;
        inst = inst.value;
        try {
          var nextValue = latestGetSnapshot();
          return !objectIs(inst, nextValue);
        } catch (error) {
          return true;
        }
      }
      function useSyncExternalStore$1(subscribe2, getSnapshot) {
        return getSnapshot();
      }
      "undefined" !== typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ && "function" === typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.registerInternalModuleStart && __REACT_DEVTOOLS_GLOBAL_HOOK__.registerInternalModuleStart(Error());
      var React3 = require_react(), objectIs = "function" === typeof Object.is ? Object.is : is, useState6 = React3.useState, useEffect7 = React3.useEffect, useLayoutEffect3 = React3.useLayoutEffect, useDebugValue = React3.useDebugValue, didWarnOld18Alpha = false, didWarnUncachedGetSnapshot = false, shim = "undefined" === typeof window || "undefined" === typeof window.document || "undefined" === typeof window.document.createElement ? useSyncExternalStore$1 : useSyncExternalStore$2;
      exports.useSyncExternalStore = void 0 !== React3.useSyncExternalStore ? React3.useSyncExternalStore : shim;
      "undefined" !== typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ && "function" === typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.registerInternalModuleStop && __REACT_DEVTOOLS_GLOBAL_HOOK__.registerInternalModuleStop(Error());
    })();
  }
});

// node_modules/use-sync-external-store/shim/index.js
var require_shim = __commonJS({
  "node_modules/use-sync-external-store/shim/index.js"(exports, module) {
    "use strict";
    if (false) {
      module.exports = null;
    } else {
      module.exports = require_use_sync_external_store_shim_development();
    }
  }
});

// node_modules/use-sync-external-store/cjs/use-sync-external-store-shim/with-selector.development.js
var require_with_selector_development = __commonJS({
  "node_modules/use-sync-external-store/cjs/use-sync-external-store-shim/with-selector.development.js"(exports) {
    "use strict";
    (function() {
      function is(x, y) {
        return x === y && (0 !== x || 1 / x === 1 / y) || x !== x && y !== y;
      }
      "undefined" !== typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ && "function" === typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.registerInternalModuleStart && __REACT_DEVTOOLS_GLOBAL_HOOK__.registerInternalModuleStart(Error());
      var React3 = require_react(), shim = require_shim(), objectIs = "function" === typeof Object.is ? Object.is : is, useSyncExternalStore = shim.useSyncExternalStore, useRef7 = React3.useRef, useEffect7 = React3.useEffect, useMemo4 = React3.useMemo, useDebugValue = React3.useDebugValue;
      exports.useSyncExternalStoreWithSelector = function(subscribe2, getSnapshot, getServerSnapshot, selector, isEqual) {
        var instRef = useRef7(null);
        if (null === instRef.current) {
          var inst = { hasValue: false, value: null };
          instRef.current = inst;
        } else inst = instRef.current;
        instRef = useMemo4(
          function() {
            function memoizedSelector(nextSnapshot) {
              if (!hasMemo) {
                hasMemo = true;
                memoizedSnapshot = nextSnapshot;
                nextSnapshot = selector(nextSnapshot);
                if (void 0 !== isEqual && inst.hasValue) {
                  var currentSelection = inst.value;
                  if (isEqual(currentSelection, nextSnapshot))
                    return memoizedSelection = currentSelection;
                }
                return memoizedSelection = nextSnapshot;
              }
              currentSelection = memoizedSelection;
              if (objectIs(memoizedSnapshot, nextSnapshot))
                return currentSelection;
              var nextSelection = selector(nextSnapshot);
              if (void 0 !== isEqual && isEqual(currentSelection, nextSelection))
                return memoizedSnapshot = nextSnapshot, currentSelection;
              memoizedSnapshot = nextSnapshot;
              return memoizedSelection = nextSelection;
            }
            var hasMemo = false, memoizedSnapshot, memoizedSelection, maybeGetServerSnapshot = void 0 === getServerSnapshot ? null : getServerSnapshot;
            return [
              function() {
                return memoizedSelector(getSnapshot());
              },
              null === maybeGetServerSnapshot ? void 0 : function() {
                return memoizedSelector(maybeGetServerSnapshot());
              }
            ];
          },
          [getSnapshot, getServerSnapshot, selector, isEqual]
        );
        var value = useSyncExternalStore(subscribe2, instRef[0], instRef[1]);
        useEffect7(
          function() {
            inst.hasValue = true;
            inst.value = value;
          },
          [value]
        );
        useDebugValue(value);
        return value;
      };
      "undefined" !== typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ && "function" === typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.registerInternalModuleStop && __REACT_DEVTOOLS_GLOBAL_HOOK__.registerInternalModuleStop(Error());
    })();
  }
});

// node_modules/use-sync-external-store/shim/with-selector.js
var require_with_selector = __commonJS({
  "node_modules/use-sync-external-store/shim/with-selector.js"(exports, module) {
    "use strict";
    if (false) {
      module.exports = null;
    } else {
      module.exports = require_with_selector_development();
    }
  }
});

// node_modules/@tanstack/react-router/dist/esm/utils.js
var React$1 = __toESM(require_react(), 1);
var reactUse = React$1["use"];
var useLayoutEffect2 = typeof window !== "undefined" ? React$1.useLayoutEffect : React$1.useEffect;
function usePrevious(value) {
  const ref = React$1.useRef({
    value,
    prev: null
  });
  const current = ref.current.value;
  if (value !== current) ref.current = {
    value,
    prev: current
  };
  return ref.current.prev;
}
function useIntersectionObserver(ref, callback, intersectionObserverOptions2 = {}, options = {}) {
  React$1.useEffect(() => {
    if (!ref.current || options.disabled || typeof IntersectionObserver !== "function") return;
    const observer = new IntersectionObserver(([entry]) => {
      callback(entry);
    }, intersectionObserverOptions2);
    observer.observe(ref.current);
    return () => {
      observer.disconnect();
    };
  }, [
    callback,
    intersectionObserverOptions2,
    options.disabled,
    ref
  ]);
}
function useForwardedRef(ref) {
  const innerRef = React$1.useRef(null);
  React$1.useImperativeHandle(ref, () => innerRef.current, []);
  return innerRef;
}

// node_modules/@tanstack/react-router/dist/esm/awaited.js
var React$12 = __toESM(require_react(), 1);
var import_jsx_runtime = __toESM(require_jsx_runtime(), 1);
function useAwaited({ promise: _promise }) {
  if (reactUse) return reactUse(_promise);
  const promise = defer(_promise);
  if (promise[TSR_DEFERRED_PROMISE].status === "pending") throw promise;
  if (promise[TSR_DEFERRED_PROMISE].status === "error") throw promise[TSR_DEFERRED_PROMISE].error;
  return promise[TSR_DEFERRED_PROMISE].data;
}
function Await(props) {
  const inner = (0, import_jsx_runtime.jsx)(AwaitInner, { ...props });
  if (props.fallback) return (0, import_jsx_runtime.jsx)(React$12.Suspense, {
    fallback: props.fallback,
    children: inner
  });
  return inner;
}
function AwaitInner(props) {
  const data = useAwaited(props);
  return props.children(data);
}

// node_modules/@tanstack/react-router/dist/esm/CatchBoundary.js
var React$13 = __toESM(require_react(), 1);
var import_jsx_runtime2 = __toESM(require_jsx_runtime(), 1);
function CatchBoundary(props) {
  const errorComponent = props.errorComponent ?? ErrorComponent;
  return (0, import_jsx_runtime2.jsx)(CatchBoundaryImpl, {
    getResetKey: props.getResetKey,
    onCatch: props.onCatch,
    children: ({ error, reset }) => {
      if (error) return React$13.createElement(errorComponent, {
        error,
        reset
      });
      return props.children;
    }
  });
}
var CatchBoundaryImpl = class extends React$13.Component {
  constructor(..._args) {
    super(..._args);
    this.state = { error: null };
  }
  static getDerivedStateFromProps(props, state) {
    const resetKey = props.getResetKey();
    if (state.error && state.resetKey !== resetKey) return {
      resetKey,
      error: null
    };
    return { resetKey };
  }
  static getDerivedStateFromError(error) {
    return { error };
  }
  reset() {
    this.setState({ error: null });
  }
  componentDidCatch(error, errorInfo) {
    if (this.props.onCatch) this.props.onCatch(error, errorInfo);
  }
  render() {
    return this.props.children({
      error: this.state.error,
      reset: () => {
        this.reset();
      }
    });
  }
};
function ErrorComponent({ error }) {
  const [show, setShow] = React$13.useState(true);
  return (0, import_jsx_runtime2.jsxs)("div", {
    style: {
      padding: ".5rem",
      maxWidth: "100%"
    },
    children: [
      (0, import_jsx_runtime2.jsxs)("div", {
        style: {
          display: "flex",
          alignItems: "center",
          gap: ".5rem"
        },
        children: [(0, import_jsx_runtime2.jsx)("strong", {
          style: { fontSize: "1rem" },
          children: "Something went wrong!"
        }), (0, import_jsx_runtime2.jsx)("button", {
          style: {
            appearance: "none",
            fontSize: ".6em",
            border: "1px solid currentColor",
            padding: ".1rem .2rem",
            fontWeight: "bold",
            borderRadius: ".25rem"
          },
          onClick: () => setShow((d) => !d),
          children: show ? "Hide Error" : "Show Error"
        })]
      }),
      (0, import_jsx_runtime2.jsx)("div", { style: { height: ".25rem" } }),
      show ? (0, import_jsx_runtime2.jsx)("div", { children: (0, import_jsx_runtime2.jsx)("pre", {
        style: {
          fontSize: ".7em",
          border: "1px solid red",
          borderRadius: ".25rem",
          padding: ".3rem",
          color: "red",
          overflow: "auto"
        },
        children: error.message ? (0, import_jsx_runtime2.jsx)("code", { children: error.message }) : null
      }) }) : null
    ]
  });
}

// node_modules/@tanstack/react-router/dist/esm/ClientOnly.js
var import_react = __toESM(require_react(), 1);
var import_jsx_runtime3 = __toESM(require_jsx_runtime(), 1);
function ClientOnly({ children, fallback = null }) {
  return useHydrated() ? (0, import_jsx_runtime3.jsx)(import_react.default.Fragment, { children }) : (0, import_jsx_runtime3.jsx)(import_react.default.Fragment, { children: fallback });
}
function useHydrated() {
  return import_react.default.useSyncExternalStore(subscribe, () => true, () => false);
}
function subscribe() {
  return () => {
  };
}

// node_modules/@tanstack/react-router/dist/esm/routerContext.js
var React$14 = __toESM(require_react(), 1);
var routerContext = React$14.createContext(null);

// node_modules/@tanstack/react-router/dist/esm/useRouter.js
var React$15 = __toESM(require_react(), 1);
function useRouter(opts) {
  const value = React$15.useContext(routerContext);
  if (true) {
    if (((opts == null ? void 0 : opts.warn) ?? true) && !value) console.warn("Warning: useRouter must be used inside a <RouterProvider> component!");
  }
  return value;
}

// node_modules/@tanstack/react-router/dist/esm/matchContext.js
var React$16 = __toESM(require_react(), 1);
var matchContext = React$16.createContext(void 0);
var dummyMatchContext = React$16.createContext(void 0);

// node_modules/@tanstack/react-router/dist/esm/useMatch.js
var React$17 = __toESM(require_react(), 1);

// node_modules/@tanstack/store/dist/esm/alien.js
var ReactiveFlags = ((ReactiveFlags2) => {
  ReactiveFlags2[ReactiveFlags2["None"] = 0] = "None";
  ReactiveFlags2[ReactiveFlags2["Mutable"] = 1] = "Mutable";
  ReactiveFlags2[ReactiveFlags2["Watching"] = 2] = "Watching";
  ReactiveFlags2[ReactiveFlags2["RecursedCheck"] = 4] = "RecursedCheck";
  ReactiveFlags2[ReactiveFlags2["Recursed"] = 8] = "Recursed";
  ReactiveFlags2[ReactiveFlags2["Dirty"] = 16] = "Dirty";
  ReactiveFlags2[ReactiveFlags2["Pending"] = 32] = "Pending";
  return ReactiveFlags2;
})(ReactiveFlags || {});
function createReactiveSystem({
  update,
  notify,
  unwatched
}) {
  return {
    link: link2,
    unlink: unlink2,
    propagate: propagate2,
    checkDirty: checkDirty2,
    shallowPropagate: shallowPropagate2
  };
  function link2(dep, sub, version) {
    const prevDep = sub.depsTail;
    if (prevDep !== void 0 && prevDep.dep === dep) {
      return;
    }
    const nextDep = prevDep !== void 0 ? prevDep.nextDep : sub.deps;
    if (nextDep !== void 0 && nextDep.dep === dep) {
      nextDep.version = version;
      sub.depsTail = nextDep;
      return;
    }
    const prevSub = dep.subsTail;
    if (prevSub !== void 0 && prevSub.version === version && prevSub.sub === sub) {
      return;
    }
    const newLink = sub.depsTail = dep.subsTail = {
      version,
      dep,
      sub,
      prevDep,
      nextDep,
      prevSub,
      nextSub: void 0
    };
    if (nextDep !== void 0) {
      nextDep.prevDep = newLink;
    }
    if (prevDep !== void 0) {
      prevDep.nextDep = newLink;
    } else {
      sub.deps = newLink;
    }
    if (prevSub !== void 0) {
      prevSub.nextSub = newLink;
    } else {
      dep.subs = newLink;
    }
  }
  function unlink2(link22, sub = link22.sub) {
    const dep = link22.dep;
    const prevDep = link22.prevDep;
    const nextDep = link22.nextDep;
    const nextSub = link22.nextSub;
    const prevSub = link22.prevSub;
    if (nextDep !== void 0) {
      nextDep.prevDep = prevDep;
    } else {
      sub.depsTail = prevDep;
    }
    if (prevDep !== void 0) {
      prevDep.nextDep = nextDep;
    } else {
      sub.deps = nextDep;
    }
    if (nextSub !== void 0) {
      nextSub.prevSub = prevSub;
    } else {
      dep.subsTail = prevSub;
    }
    if (prevSub !== void 0) {
      prevSub.nextSub = nextSub;
    } else if ((dep.subs = nextSub) === void 0) {
      unwatched(dep);
    }
    return nextDep;
  }
  function propagate2(link22) {
    let next = link22.nextSub;
    let stack;
    top: do {
      const sub = link22.sub;
      let flags = sub.flags;
      if (!(flags & (4 | 8 | 16 | 32))) {
        sub.flags = flags | 32;
      } else if (!(flags & (4 | 8))) {
        flags = 0;
      } else if (!(flags & 4)) {
        sub.flags = flags & -9 | 32;
      } else if (!(flags & (16 | 32)) && isValidLink(link22, sub)) {
        sub.flags = flags | (8 | 32);
        flags &= 1;
      } else {
        flags = 0;
      }
      if (flags & 2) {
        notify(sub);
      }
      if (flags & 1) {
        const subSubs = sub.subs;
        if (subSubs !== void 0) {
          const nextSub = (link22 = subSubs).nextSub;
          if (nextSub !== void 0) {
            stack = { value: next, prev: stack };
            next = nextSub;
          }
          continue;
        }
      }
      if ((link22 = next) !== void 0) {
        next = link22.nextSub;
        continue;
      }
      while (stack !== void 0) {
        link22 = stack.value;
        stack = stack.prev;
        if (link22 !== void 0) {
          next = link22.nextSub;
          continue top;
        }
      }
      break;
    } while (true);
  }
  function checkDirty2(link22, sub) {
    let stack;
    let checkDepth = 0;
    let dirty = false;
    top: do {
      const dep = link22.dep;
      const flags = dep.flags;
      if (sub.flags & 16) {
        dirty = true;
      } else if ((flags & (1 | 16)) === (1 | 16)) {
        if (update(dep)) {
          const subs = dep.subs;
          if (subs.nextSub !== void 0) {
            shallowPropagate2(subs);
          }
          dirty = true;
        }
      } else if ((flags & (1 | 32)) === (1 | 32)) {
        if (link22.nextSub !== void 0 || link22.prevSub !== void 0) {
          stack = { value: link22, prev: stack };
        }
        link22 = dep.deps;
        sub = dep;
        ++checkDepth;
        continue;
      }
      if (!dirty) {
        const nextDep = link22.nextDep;
        if (nextDep !== void 0) {
          link22 = nextDep;
          continue;
        }
      }
      while (checkDepth--) {
        const firstSub = sub.subs;
        const hasMultipleSubs = firstSub.nextSub !== void 0;
        if (hasMultipleSubs) {
          link22 = stack.value;
          stack = stack.prev;
        } else {
          link22 = firstSub;
        }
        if (dirty) {
          if (update(sub)) {
            if (hasMultipleSubs) {
              shallowPropagate2(firstSub);
            }
            sub = link22.sub;
            continue;
          }
          dirty = false;
        } else {
          sub.flags &= -33;
        }
        sub = link22.sub;
        const nextDep = link22.nextDep;
        if (nextDep !== void 0) {
          link22 = nextDep;
          continue top;
        }
      }
      return dirty;
    } while (true);
  }
  function shallowPropagate2(link22) {
    do {
      const sub = link22.sub;
      const flags = sub.flags;
      if ((flags & (32 | 16)) === 32) {
        sub.flags = flags | 16;
        if ((flags & (2 | 4)) === 2) {
          notify(sub);
        }
      }
    } while ((link22 = link22.nextSub) !== void 0);
  }
  function isValidLink(checkLink, sub) {
    let link22 = sub.depsTail;
    while (link22 !== void 0) {
      if (link22 === checkLink) {
        return true;
      }
      link22 = link22.prevDep;
    }
    return false;
  }
}

// node_modules/@tanstack/store/dist/esm/atom.js
function toObserver(nextHandler, errorHandler, completionHandler) {
  var _a, _b, _c;
  const isObserver = typeof nextHandler === "object";
  const self = isObserver ? nextHandler : void 0;
  return {
    next: (_a = isObserver ? nextHandler.next : nextHandler) == null ? void 0 : _a.bind(self),
    error: (_b = isObserver ? nextHandler.error : errorHandler) == null ? void 0 : _b.bind(self),
    complete: (_c = isObserver ? nextHandler.complete : completionHandler) == null ? void 0 : _c.bind(
      self
    )
  };
}
var queuedEffects = [];
var cycle = 0;
var { link, unlink, propagate, checkDirty, shallowPropagate } = createReactiveSystem({
  update(atom) {
    return atom._update();
  },
  // eslint-disable-next-line no-shadow
  notify(effect2) {
    queuedEffects[queuedEffectsLength++] = effect2;
    effect2.flags &= ~ReactiveFlags.Watching;
  },
  unwatched(atom) {
    if (atom.depsTail !== void 0) {
      atom.depsTail = void 0;
      atom.flags = ReactiveFlags.Mutable | ReactiveFlags.Dirty;
      purgeDeps(atom);
    }
  }
});
var notifyIndex = 0;
var queuedEffectsLength = 0;
var activeSub;
var batchDepth = 0;
function batch(fn) {
  try {
    ++batchDepth;
    fn();
  } finally {
    if (!--batchDepth) {
      flush();
    }
  }
}
function purgeDeps(sub) {
  const depsTail = sub.depsTail;
  let dep = depsTail !== void 0 ? depsTail.nextDep : sub.deps;
  while (dep !== void 0) {
    dep = unlink(dep, sub);
  }
}
function flush() {
  if (batchDepth > 0) {
    return;
  }
  while (notifyIndex < queuedEffectsLength) {
    const effect2 = queuedEffects[notifyIndex];
    queuedEffects[notifyIndex++] = void 0;
    effect2.notify();
  }
  notifyIndex = 0;
  queuedEffectsLength = 0;
}
function createAtom(valueOrFn, options) {
  const isComputed = typeof valueOrFn === "function";
  const getter = valueOrFn;
  const atom = {
    _snapshot: isComputed ? void 0 : valueOrFn,
    subs: void 0,
    subsTail: void 0,
    deps: void 0,
    depsTail: void 0,
    flags: isComputed ? ReactiveFlags.None : ReactiveFlags.Mutable,
    get() {
      if (activeSub !== void 0) {
        link(atom, activeSub, cycle);
      }
      return atom._snapshot;
    },
    subscribe(observerOrFn) {
      const obs = toObserver(observerOrFn);
      const observed = { current: false };
      const e = effect(() => {
        var _a;
        atom.get();
        if (!observed.current) {
          observed.current = true;
        } else {
          (_a = obs.next) == null ? void 0 : _a.call(obs, atom._snapshot);
        }
      });
      return {
        unsubscribe: () => {
          e.stop();
        }
      };
    },
    _update(getValue) {
      const prevSub = activeSub;
      const compare = (options == null ? void 0 : options.compare) ?? Object.is;
      if (isComputed) {
        activeSub = atom;
        ++cycle;
        atom.depsTail = void 0;
      } else if (getValue === void 0) {
        return false;
      }
      if (isComputed) {
        atom.flags = ReactiveFlags.Mutable | ReactiveFlags.RecursedCheck;
      }
      try {
        const oldValue = atom._snapshot;
        const newValue = typeof getValue === "function" ? getValue(oldValue) : getValue === void 0 && isComputed ? getter(oldValue) : getValue;
        if (oldValue === void 0 || !compare(oldValue, newValue)) {
          atom._snapshot = newValue;
          return true;
        }
        return false;
      } finally {
        activeSub = prevSub;
        if (isComputed) {
          atom.flags &= ~ReactiveFlags.RecursedCheck;
        }
        purgeDeps(atom);
      }
    }
  };
  if (isComputed) {
    atom.flags = ReactiveFlags.Mutable | ReactiveFlags.Dirty;
    atom.get = function() {
      const flags = atom.flags;
      if (flags & ReactiveFlags.Dirty || flags & ReactiveFlags.Pending && checkDirty(atom.deps, atom)) {
        if (atom._update()) {
          const subs = atom.subs;
          if (subs !== void 0) {
            shallowPropagate(subs);
          }
        }
      } else if (flags & ReactiveFlags.Pending) {
        atom.flags = flags & ~ReactiveFlags.Pending;
      }
      if (activeSub !== void 0) {
        link(atom, activeSub, cycle);
      }
      return atom._snapshot;
    };
  } else {
    atom.set = function(valueOrFn2) {
      if (atom._update(valueOrFn2)) {
        const subs = atom.subs;
        if (subs !== void 0) {
          propagate(subs);
          shallowPropagate(subs);
          flush();
        }
      }
    };
  }
  return atom;
}
function effect(fn) {
  const run = () => {
    const prevSub = activeSub;
    activeSub = effectObj;
    ++cycle;
    effectObj.depsTail = void 0;
    effectObj.flags = ReactiveFlags.Watching | ReactiveFlags.RecursedCheck;
    try {
      return fn();
    } finally {
      activeSub = prevSub;
      effectObj.flags &= ~ReactiveFlags.RecursedCheck;
      purgeDeps(effectObj);
    }
  };
  const effectObj = {
    deps: void 0,
    depsTail: void 0,
    subs: void 0,
    subsTail: void 0,
    flags: ReactiveFlags.Watching | ReactiveFlags.RecursedCheck,
    notify() {
      const flags = this.flags;
      if (flags & ReactiveFlags.Dirty || flags & ReactiveFlags.Pending && checkDirty(this.deps, this)) {
        run();
      } else {
        this.flags = ReactiveFlags.Watching;
      }
    },
    stop() {
      this.flags = ReactiveFlags.None;
      this.depsTail = void 0;
      purgeDeps(this);
    }
  };
  run();
  return effectObj;
}

// node_modules/@tanstack/react-store/dist/esm/useStore.js
var import_react2 = __toESM(require_react(), 1);
var import_with_selector = __toESM(require_with_selector(), 1);
function defaultCompare(a, b) {
  return a === b;
}
function useStore(atom, selector, compare = defaultCompare) {
  const subscribe2 = (0, import_react2.useCallback)(
    (handleStoreChange) => {
      if (!atom) {
        return () => {
        };
      }
      const { unsubscribe } = atom.subscribe(handleStoreChange);
      return unsubscribe;
    },
    [atom]
  );
  const boundGetSnapshot = (0, import_react2.useCallback)(() => atom == null ? void 0 : atom.get(), [atom]);
  const selectedSnapshot = (0, import_with_selector.useSyncExternalStoreWithSelector)(
    subscribe2,
    boundGetSnapshot,
    boundGetSnapshot,
    selector,
    compare
  );
  return selectedSnapshot;
}

// node_modules/@tanstack/react-router/dist/esm/useMatch.js
var dummyStore = {
  get() {
  },
  subscribe() {
    return { unsubscribe() {
    } };
  }
};
function useStructuralSharing(opts, router) {
  const previousResult = React$17.useRef();
  return (slice) => {
    const selected = (opts == null ? void 0 : opts.select) ? opts.select(slice) : slice;
    if ((opts == null ? void 0 : opts.structuralSharing) ?? router.options.defaultStructuralSharing) return previousResult.current = replaceEqualDeep(previousResult.current, selected);
    return selected;
  };
}
function useMatch(opts) {
  const router = useRouter();
  const nearestMatchId = React$17.useContext(opts.from ? dummyMatchContext : matchContext);
  const matchStore = opts.from ? router.stores.getRouteMatchStore(opts.from) : router.stores.matchStores.get(nearestMatchId);
  if (isServer ?? router.isServer) {
    const match = matchStore == null ? void 0 : matchStore.get();
    if (!match) {
      if (opts.shouldThrow ?? true) {
        if (true) throw new Error(`Invariant failed: Could not find ${opts.from ? `an active match from "${opts.from}"` : "a nearest match!"}`);
        invariant();
      }
      return;
    }
    return opts.select ? opts.select(match) : match;
  }
  const selector = useStructuralSharing(opts, router);
  const matchSelection = useStore(matchStore ?? dummyStore, (match) => match ? selector(match) : dummyStore);
  if (matchSelection !== dummyStore) return matchSelection;
  if (opts.shouldThrow ?? true) {
    if (true) throw new Error(`Invariant failed: Could not find ${opts.from ? `an active match from "${opts.from}"` : "a nearest match!"}`);
    invariant();
  }
}

// node_modules/@tanstack/react-router/dist/esm/useLoaderData.js
function useLoaderData(opts) {
  return useMatch({
    from: opts.from,
    strict: opts.strict,
    structuralSharing: opts.structuralSharing,
    select: (match) => {
      return opts.select ? opts.select(match.loaderData) : match.loaderData;
    }
  });
}

// node_modules/@tanstack/react-router/dist/esm/useLoaderDeps.js
function useLoaderDeps(opts) {
  const { select, ...rest } = opts;
  return useMatch({
    ...rest,
    select: (match) => {
      return select ? select(match.loaderDeps) : match.loaderDeps;
    }
  });
}

// node_modules/@tanstack/react-router/dist/esm/useParams.js
function useParams(opts) {
  return useMatch({
    from: opts.from,
    shouldThrow: opts.shouldThrow,
    structuralSharing: opts.structuralSharing,
    strict: opts.strict,
    select: (match) => {
      const params = opts.strict === false ? match.params : match._strictParams;
      return opts.select ? opts.select(params) : params;
    }
  });
}

// node_modules/@tanstack/react-router/dist/esm/useSearch.js
function useSearch(opts) {
  return useMatch({
    from: opts.from,
    strict: opts.strict,
    shouldThrow: opts.shouldThrow,
    structuralSharing: opts.structuralSharing,
    select: (match) => {
      return opts.select ? opts.select(match.search) : match.search;
    }
  });
}

// node_modules/@tanstack/react-router/dist/esm/useNavigate.js
var React$18 = __toESM(require_react(), 1);
function useNavigate(_defaultOpts) {
  const router = useRouter();
  return React$18.useCallback((options) => {
    return router.navigate({
      ...options,
      from: options.from ?? (_defaultOpts == null ? void 0 : _defaultOpts.from)
    });
  }, [_defaultOpts == null ? void 0 : _defaultOpts.from, router]);
}
function Navigate(props) {
  const router = useRouter();
  const navigate = useNavigate();
  const previousPropsRef = React$18.useRef(null);
  useLayoutEffect2(() => {
    if (previousPropsRef.current !== props) {
      navigate(props);
      previousPropsRef.current = props;
    }
  }, [
    router,
    props,
    navigate
  ]);
  return null;
}

// node_modules/@tanstack/react-router/dist/esm/useRouteContext.js
function useRouteContext(opts) {
  return useMatch({
    ...opts,
    select: (match) => opts.select ? opts.select(match.context) : match.context
  });
}

// node_modules/@tanstack/react-router/dist/esm/link.js
var React$19 = __toESM(require_react(), 1);
var import_jsx_runtime4 = __toESM(require_jsx_runtime(), 1);
var import_react_dom = __toESM(require_react_dom(), 1);
function useLinkProps(options, forwardedRef) {
  const router = useRouter();
  const innerRef = useForwardedRef(forwardedRef);
  const _isServer = isServer ?? router.isServer;
  const { activeProps, inactiveProps, activeOptions, to, preload: userPreload, preloadDelay: userPreloadDelay, preloadIntentProximity: _preloadIntentProximity, hashScrollIntoView, replace, startTransition: startTransition2, resetScroll, viewTransition, children, target, disabled, style, className, onClick, onBlur, onFocus, onMouseEnter, onMouseLeave, onTouchStart, ignoreBlocker, params: _params, search: _search, hash: _hash, state: _state, mask: _mask, reloadDocument: _reloadDocument, unsafeRelative: _unsafeRelative, from: _from, _fromLocation, ...propsSafeToSpread } = options;
  if (_isServer) {
    const safeInternal = isSafeInternal(to);
    if (typeof to === "string" && !safeInternal && to.indexOf(":") > -1) try {
      new URL(to);
      if (isDangerousProtocol(to, router.protocolAllowlist)) {
        if (true) console.warn(`Blocked Link with dangerous protocol: ${to}`);
        return {
          ...propsSafeToSpread,
          ref: innerRef,
          href: void 0,
          ...children && { children },
          ...target && { target },
          ...disabled && { disabled },
          ...style && { style },
          ...className && { className }
        };
      }
      return {
        ...propsSafeToSpread,
        ref: innerRef,
        href: to,
        ...children && { children },
        ...target && { target },
        ...disabled && { disabled },
        ...style && { style },
        ...className && { className }
      };
    } catch {
    }
    const next2 = router.buildLocation({
      ...options,
      from: options.from
    });
    const hrefOption2 = getHrefOption(next2.maskedLocation ? next2.maskedLocation.publicHref : next2.publicHref, next2.maskedLocation ? next2.maskedLocation.external : next2.external, router.history, disabled);
    const externalLink2 = (() => {
      if (hrefOption2 == null ? void 0 : hrefOption2.external) {
        if (isDangerousProtocol(hrefOption2.href, router.protocolAllowlist)) {
          if (true) console.warn(`Blocked Link with dangerous protocol: ${hrefOption2.href}`);
          return;
        }
        return hrefOption2.href;
      }
      if (safeInternal) return void 0;
      if (typeof to === "string" && to.indexOf(":") > -1) try {
        new URL(to);
        if (isDangerousProtocol(to, router.protocolAllowlist)) {
          if (true) console.warn(`Blocked Link with dangerous protocol: ${to}`);
          return;
        }
        return to;
      } catch {
      }
    })();
    const isActive2 = (() => {
      if (externalLink2) return false;
      const currentLocation2 = router.stores.location.get();
      const exact = (activeOptions == null ? void 0 : activeOptions.exact) ?? false;
      if (exact) {
        if (!exactPathTest(currentLocation2.pathname, next2.pathname, router.basepath)) return false;
      } else {
        const currentPathSplit = removeTrailingSlash(currentLocation2.pathname, router.basepath);
        const nextPathSplit = removeTrailingSlash(next2.pathname, router.basepath);
        if (!(currentPathSplit.startsWith(nextPathSplit) && (currentPathSplit.length === nextPathSplit.length || currentPathSplit[nextPathSplit.length] === "/"))) return false;
      }
      if ((activeOptions == null ? void 0 : activeOptions.includeSearch) ?? true) {
        if (currentLocation2.search !== next2.search) {
          const currentSearchEmpty = !currentLocation2.search || typeof currentLocation2.search === "object" && !hasKeys(currentLocation2.search);
          const nextSearchEmpty = !next2.search || typeof next2.search === "object" && !hasKeys(next2.search);
          if (!(currentSearchEmpty && nextSearchEmpty)) {
            if (!deepEqual(currentLocation2.search, next2.search, {
              partial: !exact,
              ignoreUndefined: !(activeOptions == null ? void 0 : activeOptions.explicitUndefined)
            })) return false;
          }
        }
      }
      if (activeOptions == null ? void 0 : activeOptions.includeHash) return false;
      return true;
    })();
    if (externalLink2) return {
      ...propsSafeToSpread,
      ref: innerRef,
      href: externalLink2,
      ...children && { children },
      ...target && { target },
      ...disabled && { disabled },
      ...style && { style },
      ...className && { className }
    };
    const resolvedActiveProps2 = isActive2 ? functionalUpdate(activeProps, {}) ?? STATIC_ACTIVE_OBJECT : STATIC_EMPTY_OBJECT;
    const resolvedInactiveProps2 = isActive2 ? STATIC_EMPTY_OBJECT : functionalUpdate(inactiveProps, {}) ?? STATIC_EMPTY_OBJECT;
    const resolvedStyle2 = (() => {
      const baseStyle = style;
      const activeStyle = resolvedActiveProps2.style;
      const inactiveStyle = resolvedInactiveProps2.style;
      if (!baseStyle && !activeStyle && !inactiveStyle) return;
      if (baseStyle && !activeStyle && !inactiveStyle) return baseStyle;
      if (!baseStyle && activeStyle && !inactiveStyle) return activeStyle;
      if (!baseStyle && !activeStyle && inactiveStyle) return inactiveStyle;
      return {
        ...baseStyle,
        ...activeStyle,
        ...inactiveStyle
      };
    })();
    const resolvedClassName2 = (() => {
      const baseClassName = className;
      const activeClassName = resolvedActiveProps2.className;
      const inactiveClassName = resolvedInactiveProps2.className;
      if (!baseClassName && !activeClassName && !inactiveClassName) return "";
      let out = "";
      if (baseClassName) out = baseClassName;
      if (activeClassName) out = out ? `${out} ${activeClassName}` : activeClassName;
      if (inactiveClassName) out = out ? `${out} ${inactiveClassName}` : inactiveClassName;
      return out;
    })();
    return {
      ...propsSafeToSpread,
      ...resolvedActiveProps2,
      ...resolvedInactiveProps2,
      href: hrefOption2 == null ? void 0 : hrefOption2.href,
      ref: innerRef,
      disabled: !!disabled,
      target,
      ...resolvedStyle2 && { style: resolvedStyle2 },
      ...resolvedClassName2 && { className: resolvedClassName2 },
      ...disabled && STATIC_DISABLED_PROPS,
      ...isActive2 && STATIC_ACTIVE_PROPS
    };
  }
  const isHydrated = useHydrated();
  const _options = React$19.useMemo(() => options, [
    router,
    options.from,
    options._fromLocation,
    options.hash,
    options.to,
    options.search,
    options.params,
    options.state,
    options.mask,
    options.unsafeRelative
  ]);
  const currentLocation = useStore(router.stores.location, (l) => l, (prev, next2) => prev.href === next2.href);
  const next = React$19.useMemo(() => {
    const opts = {
      _fromLocation: currentLocation,
      ..._options
    };
    return router.buildLocation(opts);
  }, [
    router,
    currentLocation,
    _options
  ]);
  const hrefOptionPublicHref = next.maskedLocation ? next.maskedLocation.publicHref : next.publicHref;
  const hrefOptionExternal = next.maskedLocation ? next.maskedLocation.external : next.external;
  const hrefOption = React$19.useMemo(() => getHrefOption(hrefOptionPublicHref, hrefOptionExternal, router.history, disabled), [
    disabled,
    hrefOptionExternal,
    hrefOptionPublicHref,
    router.history
  ]);
  const externalLink = React$19.useMemo(() => {
    if (hrefOption == null ? void 0 : hrefOption.external) {
      if (isDangerousProtocol(hrefOption.href, router.protocolAllowlist)) {
        if (true) console.warn(`Blocked Link with dangerous protocol: ${hrefOption.href}`);
        return;
      }
      return hrefOption.href;
    }
    if (isSafeInternal(to)) return void 0;
    if (typeof to !== "string" || to.indexOf(":") === -1) return void 0;
    try {
      new URL(to);
      if (isDangerousProtocol(to, router.protocolAllowlist)) {
        if (true) console.warn(`Blocked Link with dangerous protocol: ${to}`);
        return;
      }
      return to;
    } catch {
    }
  }, [
    to,
    hrefOption,
    router.protocolAllowlist
  ]);
  const isActive = React$19.useMemo(() => {
    if (externalLink) return false;
    if (activeOptions == null ? void 0 : activeOptions.exact) {
      if (!exactPathTest(currentLocation.pathname, next.pathname, router.basepath)) return false;
    } else {
      const currentPathSplit = removeTrailingSlash(currentLocation.pathname, router.basepath);
      const nextPathSplit = removeTrailingSlash(next.pathname, router.basepath);
      if (!(currentPathSplit.startsWith(nextPathSplit) && (currentPathSplit.length === nextPathSplit.length || currentPathSplit[nextPathSplit.length] === "/"))) return false;
    }
    if ((activeOptions == null ? void 0 : activeOptions.includeSearch) ?? true) {
      if (!deepEqual(currentLocation.search, next.search, {
        partial: !(activeOptions == null ? void 0 : activeOptions.exact),
        ignoreUndefined: !(activeOptions == null ? void 0 : activeOptions.explicitUndefined)
      })) return false;
    }
    if (activeOptions == null ? void 0 : activeOptions.includeHash) return isHydrated && currentLocation.hash === next.hash;
    return true;
  }, [
    activeOptions == null ? void 0 : activeOptions.exact,
    activeOptions == null ? void 0 : activeOptions.explicitUndefined,
    activeOptions == null ? void 0 : activeOptions.includeHash,
    activeOptions == null ? void 0 : activeOptions.includeSearch,
    currentLocation,
    externalLink,
    isHydrated,
    next.hash,
    next.pathname,
    next.search,
    router.basepath
  ]);
  const resolvedActiveProps = isActive ? functionalUpdate(activeProps, {}) ?? STATIC_ACTIVE_OBJECT : STATIC_EMPTY_OBJECT;
  const resolvedInactiveProps = isActive ? STATIC_EMPTY_OBJECT : functionalUpdate(inactiveProps, {}) ?? STATIC_EMPTY_OBJECT;
  const resolvedClassName = [
    className,
    resolvedActiveProps.className,
    resolvedInactiveProps.className
  ].filter(Boolean).join(" ");
  const resolvedStyle = (style || resolvedActiveProps.style || resolvedInactiveProps.style) && {
    ...style,
    ...resolvedActiveProps.style,
    ...resolvedInactiveProps.style
  };
  const [isTransitioning, setIsTransitioning] = React$19.useState(false);
  const hasRenderFetched = React$19.useRef(false);
  const preload = options.reloadDocument || externalLink ? false : userPreload ?? router.options.defaultPreload;
  const preloadDelay = userPreloadDelay ?? router.options.defaultPreloadDelay ?? 0;
  const doPreload = React$19.useCallback(() => {
    router.preloadRoute({
      ..._options,
      _builtLocation: next
    }).catch((err) => {
      console.warn(err);
      console.warn(preloadWarning);
    });
  }, [
    router,
    _options,
    next
  ]);
  useIntersectionObserver(innerRef, React$19.useCallback((entry) => {
    if (entry == null ? void 0 : entry.isIntersecting) doPreload();
  }, [doPreload]), intersectionObserverOptions, { disabled: !!disabled || !(preload === "viewport") });
  React$19.useEffect(() => {
    if (hasRenderFetched.current) return;
    if (!disabled && preload === "render") {
      doPreload();
      hasRenderFetched.current = true;
    }
  }, [
    disabled,
    doPreload,
    preload
  ]);
  const handleClick = (e) => {
    const elementTarget = e.currentTarget.getAttribute("target");
    const effectiveTarget = target !== void 0 ? target : elementTarget;
    if (!disabled && !isCtrlEvent(e) && !e.defaultPrevented && (!effectiveTarget || effectiveTarget === "_self") && e.button === 0) {
      e.preventDefault();
      (0, import_react_dom.flushSync)(() => {
        setIsTransitioning(true);
      });
      const unsub = router.subscribe("onResolved", () => {
        unsub();
        setIsTransitioning(false);
      });
      router.navigate({
        ..._options,
        replace,
        resetScroll,
        hashScrollIntoView,
        startTransition: startTransition2,
        viewTransition,
        ignoreBlocker
      });
    }
  };
  if (externalLink) return {
    ...propsSafeToSpread,
    ref: innerRef,
    href: externalLink,
    ...children && { children },
    ...target && { target },
    ...disabled && { disabled },
    ...style && { style },
    ...className && { className },
    ...onClick && { onClick },
    ...onBlur && { onBlur },
    ...onFocus && { onFocus },
    ...onMouseEnter && { onMouseEnter },
    ...onMouseLeave && { onMouseLeave },
    ...onTouchStart && { onTouchStart }
  };
  const enqueueIntentPreload = (e) => {
    if (disabled || preload !== "intent") return;
    if (!preloadDelay) {
      doPreload();
      return;
    }
    const eventTarget = e.currentTarget;
    if (timeoutMap.has(eventTarget)) return;
    const id = setTimeout(() => {
      timeoutMap.delete(eventTarget);
      doPreload();
    }, preloadDelay);
    timeoutMap.set(eventTarget, id);
  };
  const handleTouchStart = (_) => {
    if (disabled || preload !== "intent") return;
    doPreload();
  };
  const handleLeave = (e) => {
    if (disabled || !preload || !preloadDelay) return;
    const eventTarget = e.currentTarget;
    const id = timeoutMap.get(eventTarget);
    if (id) {
      clearTimeout(id);
      timeoutMap.delete(eventTarget);
    }
  };
  return {
    ...propsSafeToSpread,
    ...resolvedActiveProps,
    ...resolvedInactiveProps,
    href: hrefOption == null ? void 0 : hrefOption.href,
    ref: innerRef,
    onClick: composeHandlers([onClick, handleClick]),
    onBlur: composeHandlers([onBlur, handleLeave]),
    onFocus: composeHandlers([onFocus, enqueueIntentPreload]),
    onMouseEnter: composeHandlers([onMouseEnter, enqueueIntentPreload]),
    onMouseLeave: composeHandlers([onMouseLeave, handleLeave]),
    onTouchStart: composeHandlers([onTouchStart, handleTouchStart]),
    disabled: !!disabled,
    target,
    ...resolvedStyle && { style: resolvedStyle },
    ...resolvedClassName && { className: resolvedClassName },
    ...disabled && STATIC_DISABLED_PROPS,
    ...isActive && STATIC_ACTIVE_PROPS,
    ...isHydrated && isTransitioning && STATIC_TRANSITIONING_PROPS
  };
}
var STATIC_EMPTY_OBJECT = {};
var STATIC_ACTIVE_OBJECT = { className: "active" };
var STATIC_DISABLED_PROPS = {
  role: "link",
  "aria-disabled": true
};
var STATIC_ACTIVE_PROPS = {
  "data-status": "active",
  "aria-current": "page"
};
var STATIC_TRANSITIONING_PROPS = { "data-transitioning": "transitioning" };
var timeoutMap = /* @__PURE__ */ new WeakMap();
var intersectionObserverOptions = { rootMargin: "100px" };
var composeHandlers = (handlers) => (e) => {
  for (const handler of handlers) {
    if (!handler) continue;
    if (e.defaultPrevented) return;
    handler(e);
  }
};
function getHrefOption(publicHref, external, history, disabled) {
  if (disabled) return void 0;
  if (external) return {
    href: publicHref,
    external: true
  };
  return {
    href: history.createHref(publicHref) || "/",
    external: false
  };
}
function isSafeInternal(to) {
  if (typeof to !== "string") return false;
  const zero = to.charCodeAt(0);
  if (zero === 47) return to.charCodeAt(1) !== 47;
  return zero === 46;
}
function createLink(Comp) {
  return React$19.forwardRef(function CreatedLink(props, ref) {
    return (0, import_jsx_runtime4.jsx)(Link, {
      ...props,
      _asChild: Comp,
      ref
    });
  });
}
var Link = React$19.forwardRef((props, ref) => {
  const { _asChild, ...rest } = props;
  const { type: _type, ...linkProps } = useLinkProps(rest, ref);
  const children = typeof rest.children === "function" ? rest.children({ isActive: linkProps["data-status"] === "active" }) : rest.children;
  if (!_asChild) {
    const { disabled: _, ...rest2 } = linkProps;
    return React$19.createElement("a", rest2, children);
  }
  return React$19.createElement(_asChild, linkProps, children);
});
function isCtrlEvent(e) {
  return !!(e.metaKey || e.altKey || e.ctrlKey || e.shiftKey);
}
var linkOptions = (options) => {
  return options;
};

// node_modules/@tanstack/react-router/dist/esm/route.js
var import_react3 = __toESM(require_react(), 1);
var import_jsx_runtime5 = __toESM(require_jsx_runtime(), 1);
function getRouteApi(id) {
  return new RouteApi({ id });
}
var RouteApi = class extends BaseRouteApi {
  /**
  * @deprecated Use the `getRouteApi` function instead.
  */
  constructor({ id }) {
    super({ id });
    this.useMatch = (opts) => {
      return useMatch({
        select: opts == null ? void 0 : opts.select,
        from: this.id,
        structuralSharing: opts == null ? void 0 : opts.structuralSharing
      });
    };
    this.useRouteContext = (opts) => {
      return useRouteContext({
        ...opts,
        from: this.id
      });
    };
    this.useSearch = (opts) => {
      return useSearch({
        select: opts == null ? void 0 : opts.select,
        structuralSharing: opts == null ? void 0 : opts.structuralSharing,
        from: this.id
      });
    };
    this.useParams = (opts) => {
      return useParams({
        select: opts == null ? void 0 : opts.select,
        structuralSharing: opts == null ? void 0 : opts.structuralSharing,
        from: this.id
      });
    };
    this.useLoaderDeps = (opts) => {
      return useLoaderDeps({
        ...opts,
        from: this.id,
        strict: false
      });
    };
    this.useLoaderData = (opts) => {
      return useLoaderData({
        ...opts,
        from: this.id,
        strict: false
      });
    };
    this.useNavigate = () => {
      return useNavigate({ from: useRouter().routesById[this.id].fullPath });
    };
    this.notFound = (opts) => {
      return notFound({
        routeId: this.id,
        ...opts
      });
    };
    this.Link = import_react3.default.forwardRef((props, ref) => {
      const fullPath = useRouter().routesById[this.id].fullPath;
      return (0, import_jsx_runtime5.jsx)(Link, {
        ref,
        from: fullPath,
        ...props
      });
    });
  }
};
var Route = class extends BaseRoute {
  /**
  * @deprecated Use the `createRoute` function instead.
  */
  constructor(options) {
    super(options);
    this.useMatch = (opts) => {
      return useMatch({
        select: opts == null ? void 0 : opts.select,
        from: this.id,
        structuralSharing: opts == null ? void 0 : opts.structuralSharing
      });
    };
    this.useRouteContext = (opts) => {
      return useRouteContext({
        ...opts,
        from: this.id
      });
    };
    this.useSearch = (opts) => {
      return useSearch({
        select: opts == null ? void 0 : opts.select,
        structuralSharing: opts == null ? void 0 : opts.structuralSharing,
        from: this.id
      });
    };
    this.useParams = (opts) => {
      return useParams({
        select: opts == null ? void 0 : opts.select,
        structuralSharing: opts == null ? void 0 : opts.structuralSharing,
        from: this.id
      });
    };
    this.useLoaderDeps = (opts) => {
      return useLoaderDeps({
        ...opts,
        from: this.id
      });
    };
    this.useLoaderData = (opts) => {
      return useLoaderData({
        ...opts,
        from: this.id
      });
    };
    this.useNavigate = () => {
      return useNavigate({ from: this.fullPath });
    };
    this.Link = import_react3.default.forwardRef((props, ref) => {
      return (0, import_jsx_runtime5.jsx)(Link, {
        ref,
        from: this.fullPath,
        ...props
      });
    });
  }
};
function createRoute(options) {
  return new Route(options);
}
function createRootRouteWithContext() {
  return (options) => {
    return createRootRoute(options);
  };
}
var rootRouteWithContext = createRootRouteWithContext;
var RootRoute = class extends BaseRootRoute {
  /**
  * @deprecated `RootRoute` is now an internal implementation detail. Use `createRootRoute()` instead.
  */
  constructor(options) {
    super(options);
    this.useMatch = (opts) => {
      return useMatch({
        select: opts == null ? void 0 : opts.select,
        from: this.id,
        structuralSharing: opts == null ? void 0 : opts.structuralSharing
      });
    };
    this.useRouteContext = (opts) => {
      return useRouteContext({
        ...opts,
        from: this.id
      });
    };
    this.useSearch = (opts) => {
      return useSearch({
        select: opts == null ? void 0 : opts.select,
        structuralSharing: opts == null ? void 0 : opts.structuralSharing,
        from: this.id
      });
    };
    this.useParams = (opts) => {
      return useParams({
        select: opts == null ? void 0 : opts.select,
        structuralSharing: opts == null ? void 0 : opts.structuralSharing,
        from: this.id
      });
    };
    this.useLoaderDeps = (opts) => {
      return useLoaderDeps({
        ...opts,
        from: this.id
      });
    };
    this.useLoaderData = (opts) => {
      return useLoaderData({
        ...opts,
        from: this.id
      });
    };
    this.useNavigate = () => {
      return useNavigate({ from: this.fullPath });
    };
    this.Link = import_react3.default.forwardRef((props, ref) => {
      return (0, import_jsx_runtime5.jsx)(Link, {
        ref,
        from: this.fullPath,
        ...props
      });
    });
  }
};
function createRootRoute(options) {
  return new RootRoute(options);
}
function createRouteMask(opts) {
  return opts;
}
var NotFoundRoute = class extends Route {
  constructor(options) {
    super({
      ...options,
      id: "404"
    });
  }
};

// node_modules/@tanstack/react-router/dist/esm/fileRoute.js
function createFileRoute(path) {
  return new FileRoute(path, { silent: true }).createRoute;
}
var FileRoute = class {
  constructor(path, _opts) {
    this.path = path;
    this.createRoute = (options) => {
      if (true) {
        if (!this.silent) console.warn("Warning: FileRoute is deprecated and will be removed in the next major version. Use the createFileRoute(path)(options) function instead.");
      }
      const route = createRoute(options);
      route.isRoot = false;
      return route;
    };
    this.silent = _opts == null ? void 0 : _opts.silent;
  }
};
function FileRouteLoader(_path) {
  if (true) console.warn(`Warning: FileRouteLoader is deprecated and will be removed in the next major version. Please place the loader function in the main route file, inside the \`createFileRoute('/path/to/file')(options)\` options`);
  return (loaderFn) => loaderFn;
}
var LazyRoute = class {
  constructor(opts) {
    this.useMatch = (opts2) => {
      return useMatch({
        select: opts2 == null ? void 0 : opts2.select,
        from: this.options.id,
        structuralSharing: opts2 == null ? void 0 : opts2.structuralSharing
      });
    };
    this.useRouteContext = (opts2) => {
      return useRouteContext({
        ...opts2,
        from: this.options.id
      });
    };
    this.useSearch = (opts2) => {
      return useSearch({
        select: opts2 == null ? void 0 : opts2.select,
        structuralSharing: opts2 == null ? void 0 : opts2.structuralSharing,
        from: this.options.id
      });
    };
    this.useParams = (opts2) => {
      return useParams({
        select: opts2 == null ? void 0 : opts2.select,
        structuralSharing: opts2 == null ? void 0 : opts2.structuralSharing,
        from: this.options.id
      });
    };
    this.useLoaderDeps = (opts2) => {
      return useLoaderDeps({
        ...opts2,
        from: this.options.id
      });
    };
    this.useLoaderData = (opts2) => {
      return useLoaderData({
        ...opts2,
        from: this.options.id
      });
    };
    this.useNavigate = () => {
      return useNavigate({ from: useRouter().routesById[this.options.id].fullPath });
    };
    this.options = opts;
  }
};
function createLazyRoute(id) {
  return (opts) => {
    return new LazyRoute({
      id,
      ...opts
    });
  };
}
function createLazyFileRoute(id) {
  if (typeof id === "object") return new LazyRoute(id);
  return (opts) => new LazyRoute({
    id,
    ...opts
  });
}

// node_modules/@tanstack/react-router/dist/esm/lazyRouteComponent.js
var React$110 = __toESM(require_react(), 1);
function lazyRouteComponent(importer, exportName) {
  let loadPromise;
  let comp;
  let error;
  let reload;
  const load = () => {
    if (!loadPromise) loadPromise = importer().then((res) => {
      loadPromise = void 0;
      comp = res[exportName ?? "default"];
    }).catch((err) => {
      error = err;
      if (isModuleNotFoundError(error)) {
        if (error instanceof Error && typeof window !== "undefined" && typeof sessionStorage !== "undefined") {
          const storageKey = `tanstack_router_reload:${error.message}`;
          if (!sessionStorage.getItem(storageKey)) {
            sessionStorage.setItem(storageKey, "1");
            reload = true;
          }
        }
      }
    });
    return loadPromise;
  };
  const lazyComp = function Lazy(props) {
    if (reload) {
      window.location.reload();
      throw new Promise(() => {
      });
    }
    if (error) throw error;
    if (!comp) if (reactUse) reactUse(load());
    else throw load();
    return React$110.createElement(comp, props);
  };
  lazyComp.preload = load;
  return lazyComp;
}

// node_modules/@tanstack/react-router/dist/esm/not-found.js
var import_react4 = __toESM(require_react(), 1);
var import_jsx_runtime6 = __toESM(require_jsx_runtime(), 1);
function CatchNotFound(props) {
  const router = useRouter();
  if (isServer ?? router.isServer) {
    const resetKey2 = `not-found-${router.stores.location.get().pathname}-${router.stores.status.get()}`;
    return (0, import_jsx_runtime6.jsx)(CatchBoundary, {
      getResetKey: () => resetKey2,
      onCatch: (error, errorInfo) => {
        var _a;
        if (isNotFound(error)) (_a = props.onCatch) == null ? void 0 : _a.call(props, error, errorInfo);
        else throw error;
      },
      errorComponent: ({ error }) => {
        var _a;
        if (isNotFound(error)) return (_a = props.fallback) == null ? void 0 : _a.call(props, error);
        else throw error;
      },
      children: props.children
    });
  }
  const resetKey = `not-found-${useStore(router.stores.location, (location) => location.pathname)}-${useStore(router.stores.status, (status) => status)}`;
  return (0, import_jsx_runtime6.jsx)(CatchBoundary, {
    getResetKey: () => resetKey,
    onCatch: (error, errorInfo) => {
      var _a;
      if (isNotFound(error)) (_a = props.onCatch) == null ? void 0 : _a.call(props, error, errorInfo);
      else throw error;
    },
    errorComponent: ({ error }) => {
      var _a;
      if (isNotFound(error)) return (_a = props.fallback) == null ? void 0 : _a.call(props, error);
      else throw error;
    },
    children: props.children
  });
}
function DefaultGlobalNotFound() {
  return (0, import_jsx_runtime6.jsx)("p", { children: "Not Found" });
}

// node_modules/@tanstack/react-router/dist/esm/ScriptOnce.js
var import_jsx_runtime7 = __toESM(require_jsx_runtime(), 1);
function ScriptOnce({ children }) {
  var _a;
  const router = useRouter();
  if (!(isServer ?? router.isServer)) return null;
  return (0, import_jsx_runtime7.jsx)("script", {
    nonce: (_a = router.options.ssr) == null ? void 0 : _a.nonce,
    dangerouslySetInnerHTML: { __html: children + ";document.currentScript.remove()" }
  });
}

// node_modules/@tanstack/react-router/dist/esm/SafeFragment.js
var import_react5 = __toESM(require_react(), 1);
var import_jsx_runtime8 = __toESM(require_jsx_runtime(), 1);
function SafeFragment(props) {
  return (0, import_jsx_runtime8.jsx)(import_jsx_runtime8.Fragment, { children: props.children });
}

// node_modules/@tanstack/react-router/dist/esm/renderRouteNotFound.js
var import_react6 = __toESM(require_react(), 1);
var import_jsx_runtime9 = __toESM(require_jsx_runtime(), 1);
function renderRouteNotFound(router, route, data) {
  if (!route.options.notFoundComponent) {
    if (router.options.defaultNotFoundComponent) return (0, import_jsx_runtime9.jsx)(router.options.defaultNotFoundComponent, { ...data });
    if (true) {
      if (!route.options.notFoundComponent) console.warn(`Warning: A notFoundError was encountered on the route with ID "${route.id}", but a notFoundComponent option was not configured, nor was a router level defaultNotFoundComponent configured. Consider configuring at least one of these to avoid TanStack Router's overly generic defaultNotFoundComponent (<p>Not Found</p>)`);
    }
    return (0, import_jsx_runtime9.jsx)(DefaultGlobalNotFound, {});
  }
  return (0, import_jsx_runtime9.jsx)(route.options.notFoundComponent, { ...data });
}

// node_modules/@tanstack/react-router/dist/esm/scroll-restoration.js
var import_jsx_runtime10 = __toESM(require_jsx_runtime(), 1);

// node_modules/@tanstack/router-core/dist/esm/scroll-restoration-script/client.js
function getScrollRestorationScriptForRouter(_router) {
  return null;
}

// node_modules/@tanstack/react-router/dist/esm/scroll-restoration.js
function ScrollRestoration() {
  const script = getScrollRestorationScriptForRouter(useRouter());
  if (!script) return null;
  return (0, import_jsx_runtime10.jsx)(ScriptOnce, { children: script });
}

// node_modules/@tanstack/react-router/dist/esm/Match.js
var React$111 = __toESM(require_react(), 1);
var import_jsx_runtime11 = __toESM(require_jsx_runtime(), 1);
var matchViewFieldsEqual = (a, b) => a.routeId === b.routeId && a._displayPending === b._displayPending;
var outletMatchSelectionEqual = (a, b) => a[0] === b[0] && a[1] === b[1];
var Match = React$111.memo(function MatchImpl({ matchId }) {
  var _a, _b;
  const router = useRouter();
  if (isServer ?? router.isServer) {
    const match2 = (_a = router.stores.matchStores.get(matchId)) == null ? void 0 : _a.get();
    if (!match2) {
      if (true) throw new Error(`Invariant failed: Could not find match for matchId "${matchId}". Please file an issue!`);
      invariant();
    }
    const routeId = match2.routeId;
    const parentRouteId = (_b = router.routesById[routeId].parentRoute) == null ? void 0 : _b.id;
    return (0, import_jsx_runtime11.jsx)(MatchView, {
      router,
      matchId,
      resetKey: router.stores.loadedAt.get(),
      matchState: {
        routeId,
        ssr: match2.ssr,
        _displayPending: match2._displayPending,
        parentRouteId
      }
    });
  }
  const matchStore = router.stores.matchStores.get(matchId);
  if (!matchStore) {
    if (true) throw new Error(`Invariant failed: Could not find match for matchId "${matchId}". Please file an issue!`);
    invariant();
  }
  const resetKey = useStore(router.stores.loadedAt, (loadedAt) => loadedAt);
  const match = useStore(matchStore, (value) => value, matchViewFieldsEqual);
  return (0, import_jsx_runtime11.jsx)(MatchView, {
    router,
    matchId,
    resetKey,
    matchState: React$111.useMemo(() => {
      var _a2;
      const routeId = match.routeId;
      const parentRouteId = (_a2 = router.routesById[routeId].parentRoute) == null ? void 0 : _a2.id;
      return {
        routeId,
        ssr: match.ssr,
        _displayPending: match._displayPending,
        parentRouteId
      };
    }, [
      match._displayPending,
      match.routeId,
      match.ssr,
      router.routesById
    ])
  });
});
function MatchView({ router, matchId, resetKey, matchState }) {
  var _a, _b;
  const route = router.routesById[matchState.routeId];
  const PendingComponent = route.options.pendingComponent ?? router.options.defaultPendingComponent;
  const pendingElement = PendingComponent ? (0, import_jsx_runtime11.jsx)(PendingComponent, {}) : null;
  const routeErrorComponent = route.options.errorComponent ?? router.options.defaultErrorComponent;
  const routeOnCatch = route.options.onCatch ?? router.options.defaultOnCatch;
  const routeNotFoundComponent = route.isRoot ? route.options.notFoundComponent ?? ((_a = router.options.notFoundRoute) == null ? void 0 : _a.options.component) : route.options.notFoundComponent;
  const resolvedNoSsr = matchState.ssr === false || matchState.ssr === "data-only";
  const ResolvedSuspenseBoundary = (!route.isRoot || route.options.wrapInSuspense || resolvedNoSsr) && (route.options.wrapInSuspense ?? PendingComponent ?? (((_b = route.options.errorComponent) == null ? void 0 : _b.preload) || resolvedNoSsr)) ? React$111.Suspense : SafeFragment;
  const ResolvedCatchBoundary = routeErrorComponent ? CatchBoundary : SafeFragment;
  const ResolvedNotFoundBoundary = routeNotFoundComponent ? CatchNotFound : SafeFragment;
  return (0, import_jsx_runtime11.jsxs)(route.isRoot ? route.options.shellComponent ?? SafeFragment : SafeFragment, { children: [(0, import_jsx_runtime11.jsx)(matchContext.Provider, {
    value: matchId,
    children: (0, import_jsx_runtime11.jsx)(ResolvedSuspenseBoundary, {
      fallback: pendingElement,
      children: (0, import_jsx_runtime11.jsx)(ResolvedCatchBoundary, {
        getResetKey: () => resetKey,
        errorComponent: routeErrorComponent || ErrorComponent,
        onCatch: (error, errorInfo) => {
          if (isNotFound(error)) {
            error.routeId ?? (error.routeId = matchState.routeId);
            throw error;
          }
          if (true) console.warn(`Warning: Error in route match: ${matchId}`);
          routeOnCatch == null ? void 0 : routeOnCatch(error, errorInfo);
        },
        children: (0, import_jsx_runtime11.jsx)(ResolvedNotFoundBoundary, {
          fallback: (error) => {
            error.routeId ?? (error.routeId = matchState.routeId);
            if (!routeNotFoundComponent || error.routeId && error.routeId !== matchState.routeId || !error.routeId && !route.isRoot) throw error;
            return React$111.createElement(routeNotFoundComponent, error);
          },
          children: resolvedNoSsr || matchState._displayPending ? (0, import_jsx_runtime11.jsx)(ClientOnly, {
            fallback: pendingElement,
            children: (0, import_jsx_runtime11.jsx)(MatchInner, { matchId })
          }) : (0, import_jsx_runtime11.jsx)(MatchInner, { matchId })
        })
      })
    })
  }), matchState.parentRouteId === rootRouteId ? (0, import_jsx_runtime11.jsxs)(import_jsx_runtime11.Fragment, { children: [(0, import_jsx_runtime11.jsx)(OnRendered, {}), router.options.scrollRestoration && (isServer ?? router.isServer) ? (0, import_jsx_runtime11.jsx)(ScrollRestoration, {}) : null] }) : null] });
}
function OnRendered() {
  const router = useRouter();
  if (isServer ?? router.isServer) return null;
  const prevResolvedLocationRef = React$111.useRef();
  useLayoutEffect2(() => {
    const currentResolvedLocation = router.stores.resolvedLocation.get();
    const previousResolvedLocation = prevResolvedLocationRef.current;
    if (currentResolvedLocation && (!previousResolvedLocation || previousResolvedLocation.href !== currentResolvedLocation.href)) router.emit({
      type: "onRendered",
      ...getLocationChangeInfo(router.stores.location.get(), previousResolvedLocation ?? currentResolvedLocation)
    });
    prevResolvedLocationRef.current = currentResolvedLocation;
  }, [useStore(router.stores.resolvedLocation, (resolvedLocation) => resolvedLocation == null ? void 0 : resolvedLocation.state.__TSR_key), router]);
  return null;
}
var MatchInner = React$111.memo(function MatchInnerImpl({ matchId }) {
  var _a, _b;
  const router = useRouter();
  const getMatchPromise = (match2, key2) => {
    var _a2;
    return ((_a2 = router.getMatch(match2.id)) == null ? void 0 : _a2._nonReactive[key2]) ?? match2._nonReactive[key2];
  };
  if (isServer ?? router.isServer) {
    const match2 = (_a = router.stores.matchStores.get(matchId)) == null ? void 0 : _a.get();
    if (!match2) {
      if (true) throw new Error(`Invariant failed: Could not find match for matchId "${matchId}". Please file an issue!`);
      invariant();
    }
    const routeId2 = match2.routeId;
    const route2 = router.routesById[routeId2];
    const remountDeps = (_b = router.routesById[routeId2].options.remountDeps ?? router.options.defaultRemountDeps) == null ? void 0 : _b({
      routeId: routeId2,
      loaderDeps: match2.loaderDeps,
      params: match2._strictParams,
      search: match2._strictSearch
    });
    const key2 = remountDeps ? JSON.stringify(remountDeps) : void 0;
    const Comp = route2.options.component ?? router.options.defaultComponent;
    const out2 = Comp ? (0, import_jsx_runtime11.jsx)(Comp, {}, key2) : (0, import_jsx_runtime11.jsx)(Outlet, {});
    if (match2._displayPending) throw getMatchPromise(match2, "displayPendingPromise");
    if (match2._forcePending) throw getMatchPromise(match2, "minPendingPromise");
    if (match2.status === "pending") throw getMatchPromise(match2, "loadPromise");
    if (match2.status === "notFound") {
      if (!isNotFound(match2.error)) {
        if (true) throw new Error("Invariant failed: Expected a notFound error");
        invariant();
      }
      return renderRouteNotFound(router, route2, match2.error);
    }
    if (match2.status === "redirected") {
      if (!isRedirect(match2.error)) {
        if (true) throw new Error("Invariant failed: Expected a redirect error");
        invariant();
      }
      throw getMatchPromise(match2, "loadPromise");
    }
    if (match2.status === "error") return (0, import_jsx_runtime11.jsx)((route2.options.errorComponent ?? router.options.defaultErrorComponent) || ErrorComponent, {
      error: match2.error,
      reset: void 0,
      info: { componentStack: "" }
    });
    return out2;
  }
  const matchStore = router.stores.matchStores.get(matchId);
  if (!matchStore) {
    if (true) throw new Error(`Invariant failed: Could not find match for matchId "${matchId}". Please file an issue!`);
    invariant();
  }
  const match = useStore(matchStore, (value) => value);
  const routeId = match.routeId;
  const route = router.routesById[routeId];
  const key = React$111.useMemo(() => {
    var _a2;
    const remountDeps = (_a2 = router.routesById[routeId].options.remountDeps ?? router.options.defaultRemountDeps) == null ? void 0 : _a2({
      routeId,
      loaderDeps: match.loaderDeps,
      params: match._strictParams,
      search: match._strictSearch
    });
    return remountDeps ? JSON.stringify(remountDeps) : void 0;
  }, [
    routeId,
    match.loaderDeps,
    match._strictParams,
    match._strictSearch,
    router.options.defaultRemountDeps,
    router.routesById
  ]);
  const out = React$111.useMemo(() => {
    const Comp = route.options.component ?? router.options.defaultComponent;
    if (Comp) return (0, import_jsx_runtime11.jsx)(Comp, {}, key);
    return (0, import_jsx_runtime11.jsx)(Outlet, {});
  }, [
    key,
    route.options.component,
    router.options.defaultComponent
  ]);
  if (match._displayPending) throw getMatchPromise(match, "displayPendingPromise");
  if (match._forcePending) throw getMatchPromise(match, "minPendingPromise");
  if (match.status === "pending") {
    const pendingMinMs = route.options.pendingMinMs ?? router.options.defaultPendingMinMs;
    if (pendingMinMs) {
      const routerMatch = router.getMatch(match.id);
      if (routerMatch && !routerMatch._nonReactive.minPendingPromise) {
        if (!(isServer ?? router.isServer)) {
          const minPendingPromise = createControlledPromise();
          routerMatch._nonReactive.minPendingPromise = minPendingPromise;
          setTimeout(() => {
            minPendingPromise.resolve();
            routerMatch._nonReactive.minPendingPromise = void 0;
          }, pendingMinMs);
        }
      }
    }
    throw getMatchPromise(match, "loadPromise");
  }
  if (match.status === "notFound") {
    if (!isNotFound(match.error)) {
      if (true) throw new Error("Invariant failed: Expected a notFound error");
      invariant();
    }
    return renderRouteNotFound(router, route, match.error);
  }
  if (match.status === "redirected") {
    if (!isRedirect(match.error)) {
      if (true) throw new Error("Invariant failed: Expected a redirect error");
      invariant();
    }
    throw getMatchPromise(match, "loadPromise");
  }
  if (match.status === "error") {
    if (isServer ?? router.isServer) return (0, import_jsx_runtime11.jsx)((route.options.errorComponent ?? router.options.defaultErrorComponent) || ErrorComponent, {
      error: match.error,
      reset: void 0,
      info: { componentStack: "" }
    });
    throw match.error;
  }
  return out;
});
var Outlet = React$111.memo(function OutletImpl() {
  var _a;
  const router = useRouter();
  const matchId = React$111.useContext(matchContext);
  let routeId;
  let parentGlobalNotFound = false;
  let childMatchId;
  if (isServer ?? router.isServer) {
    const matches = router.stores.matches.get();
    const parentIndex = matchId ? matches.findIndex((match) => match.id === matchId) : -1;
    const parentMatch = parentIndex >= 0 ? matches[parentIndex] : void 0;
    routeId = parentMatch == null ? void 0 : parentMatch.routeId;
    parentGlobalNotFound = (parentMatch == null ? void 0 : parentMatch.globalNotFound) ?? false;
    childMatchId = parentIndex >= 0 ? (_a = matches[parentIndex + 1]) == null ? void 0 : _a.id : void 0;
  } else {
    const parentMatchStore = matchId ? router.stores.matchStores.get(matchId) : void 0;
    [routeId, parentGlobalNotFound] = useStore(parentMatchStore, (match) => [match == null ? void 0 : match.routeId, (match == null ? void 0 : match.globalNotFound) ?? false], outletMatchSelectionEqual);
    childMatchId = useStore(router.stores.matchesId, (ids) => {
      return ids[ids.findIndex((id) => id === matchId) + 1];
    });
  }
  const route = routeId ? router.routesById[routeId] : void 0;
  const pendingElement = router.options.defaultPendingComponent ? (0, import_jsx_runtime11.jsx)(router.options.defaultPendingComponent, {}) : null;
  if (parentGlobalNotFound) {
    if (!route) {
      if (true) throw new Error("Invariant failed: Could not resolve route for Outlet render");
      invariant();
    }
    return renderRouteNotFound(router, route, void 0);
  }
  if (!childMatchId) return null;
  const nextMatch = (0, import_jsx_runtime11.jsx)(Match, { matchId: childMatchId });
  if (routeId === rootRouteId) return (0, import_jsx_runtime11.jsx)(React$111.Suspense, {
    fallback: pendingElement,
    children: nextMatch
  });
  return nextMatch;
});

// node_modules/@tanstack/react-router/dist/esm/Transitioner.js
var React$112 = __toESM(require_react(), 1);
function Transitioner() {
  const router = useRouter();
  const mountLoadForRouter = React$112.useRef({
    router,
    mounted: false
  });
  const [isTransitioning, setIsTransitioning] = React$112.useState(false);
  const isLoading = useStore(router.stores.isLoading, (value) => value);
  const hasPending = useStore(router.stores.hasPending, (value) => value);
  const previousIsLoading = usePrevious(isLoading);
  const isAnyPending = isLoading || isTransitioning || hasPending;
  const previousIsAnyPending = usePrevious(isAnyPending);
  const isPagePending = isLoading || hasPending;
  const previousIsPagePending = usePrevious(isPagePending);
  router.startTransition = (fn) => {
    setIsTransitioning(true);
    React$112.startTransition(() => {
      fn();
      setIsTransitioning(false);
    });
  };
  React$112.useEffect(() => {
    const unsub = router.history.subscribe(router.load);
    const nextLocation = router.buildLocation({
      to: router.latestLocation.pathname,
      search: true,
      params: true,
      hash: true,
      state: true,
      _includeValidateSearch: true
    });
    if (trimPathRight(router.latestLocation.publicHref) !== trimPathRight(nextLocation.publicHref)) router.commitLocation({
      ...nextLocation,
      replace: true
    });
    return () => {
      unsub();
    };
  }, [router, router.history]);
  useLayoutEffect2(() => {
    if (typeof window !== "undefined" && router.ssr || mountLoadForRouter.current.router === router && mountLoadForRouter.current.mounted) return;
    mountLoadForRouter.current = {
      router,
      mounted: true
    };
    const tryLoad = async () => {
      try {
        await router.load();
      } catch (err) {
        console.error(err);
      }
    };
    tryLoad();
  }, [router]);
  useLayoutEffect2(() => {
    if (previousIsLoading && !isLoading) router.emit({
      type: "onLoad",
      ...getLocationChangeInfo(router.stores.location.get(), router.stores.resolvedLocation.get())
    });
  }, [
    previousIsLoading,
    router,
    isLoading
  ]);
  useLayoutEffect2(() => {
    if (previousIsPagePending && !isPagePending) router.emit({
      type: "onBeforeRouteMount",
      ...getLocationChangeInfo(router.stores.location.get(), router.stores.resolvedLocation.get())
    });
  }, [
    isPagePending,
    previousIsPagePending,
    router
  ]);
  useLayoutEffect2(() => {
    if (previousIsAnyPending && !isAnyPending) {
      const changeInfo = getLocationChangeInfo(router.stores.location.get(), router.stores.resolvedLocation.get());
      router.emit({
        type: "onResolved",
        ...changeInfo
      });
      batch(() => {
        router.stores.status.set("idle");
        router.stores.resolvedLocation.set(router.stores.location.get());
      });
    }
  }, [
    isAnyPending,
    previousIsAnyPending,
    router
  ]);
  return null;
}

// node_modules/@tanstack/react-router/dist/esm/Matches.js
var React$113 = __toESM(require_react(), 1);
var import_jsx_runtime12 = __toESM(require_jsx_runtime(), 1);
function Matches() {
  const router = useRouter();
  const PendingComponent = router.routesById[rootRouteId].options.pendingComponent ?? router.options.defaultPendingComponent;
  const pendingElement = PendingComponent ? (0, import_jsx_runtime12.jsx)(PendingComponent, {}) : null;
  const inner = (0, import_jsx_runtime12.jsxs)((isServer ?? router.isServer) || typeof document !== "undefined" && router.ssr ? SafeFragment : React$113.Suspense, {
    fallback: pendingElement,
    children: [!(isServer ?? router.isServer) && (0, import_jsx_runtime12.jsx)(Transitioner, {}), (0, import_jsx_runtime12.jsx)(MatchesInner, {})]
  });
  return router.options.InnerWrap ? (0, import_jsx_runtime12.jsx)(router.options.InnerWrap, { children: inner }) : inner;
}
function MatchesInner() {
  const router = useRouter();
  const _isServer = isServer ?? router.isServer;
  const matchId = _isServer ? router.stores.firstId.get() : useStore(router.stores.firstId, (id) => id);
  const resetKey = _isServer ? router.stores.loadedAt.get() : useStore(router.stores.loadedAt, (loadedAt) => loadedAt);
  const matchComponent = matchId ? (0, import_jsx_runtime12.jsx)(Match, { matchId }) : null;
  return (0, import_jsx_runtime12.jsx)(matchContext.Provider, {
    value: matchId,
    children: router.options.disableGlobalCatchBoundary ? matchComponent : (0, import_jsx_runtime12.jsx)(CatchBoundary, {
      getResetKey: () => resetKey,
      errorComponent: ErrorComponent,
      onCatch: true ? (error) => {
        console.warn(`Warning: The following error wasn't caught by any route! At the very least, consider setting an 'errorComponent' in your RootRoute!`);
        console.warn(`Warning: ${error.message || error.toString()}`);
      } : void 0,
      children: matchComponent
    })
  });
}
function useMatchRoute() {
  const router = useRouter();
  if (!(isServer ?? router.isServer)) useStore(router.stores.matchRouteDeps, (d) => d);
  return React$113.useCallback((opts) => {
    const { pending, caseSensitive, fuzzy, includeSearch, ...rest } = opts;
    return router.matchRoute(rest, {
      pending,
      caseSensitive,
      fuzzy,
      includeSearch
    });
  }, [router]);
}
function MatchRoute(props) {
  const params = useMatchRoute()(props);
  if (typeof props.children === "function") return props.children(params);
  return params ? props.children : null;
}
function useMatches(opts) {
  const router = useRouter();
  if (isServer ?? router.isServer) {
    const matches = router.stores.matches.get();
    return (opts == null ? void 0 : opts.select) ? opts.select(matches) : matches;
  }
  return useStore(router.stores.matches, useStructuralSharing(opts, router));
}
function useParentMatches(opts) {
  const contextMatchId = React$113.useContext(matchContext);
  return useMatches({
    select: (matches) => {
      matches = matches.slice(0, matches.findIndex((d) => d.id === contextMatchId));
      return (opts == null ? void 0 : opts.select) ? opts.select(matches) : matches;
    },
    structuralSharing: opts == null ? void 0 : opts.structuralSharing
  });
}
function useChildMatches(opts) {
  const contextMatchId = React$113.useContext(matchContext);
  return useMatches({
    select: (matches) => {
      matches = matches.slice(matches.findIndex((d) => d.id === contextMatchId) + 1);
      return (opts == null ? void 0 : opts.select) ? opts.select(matches) : matches;
    },
    structuralSharing: opts == null ? void 0 : opts.structuralSharing
  });
}

// node_modules/@tanstack/react-router/dist/esm/routerStores.js
var getStoreFactory = (opts) => {
  if (isServer ?? opts.isServer) return {
    createMutableStore: createNonReactiveMutableStore,
    createReadonlyStore: createNonReactiveReadonlyStore,
    batch: (fn) => fn()
  };
  return {
    createMutableStore: createAtom,
    createReadonlyStore: createAtom,
    batch
  };
};

// node_modules/@tanstack/react-router/dist/esm/router.js
var createRouter = (options) => {
  return new Router(options);
};
var Router = class extends RouterCore {
  constructor(options) {
    super(options, getStoreFactory);
  }
};

// node_modules/@tanstack/react-router/dist/esm/RouterProvider.js
var import_react7 = __toESM(require_react(), 1);
var import_jsx_runtime13 = __toESM(require_jsx_runtime(), 1);
function RouterContextProvider({ router, children, ...rest }) {
  if (hasKeys(rest)) router.update({
    ...router.options,
    ...rest,
    context: {
      ...router.options.context,
      ...rest.context
    }
  });
  const provider = (0, import_jsx_runtime13.jsx)(routerContext.Provider, {
    value: router,
    children
  });
  if (router.options.Wrap) return (0, import_jsx_runtime13.jsx)(router.options.Wrap, { children: provider });
  return provider;
}
function RouterProvider({ router, ...rest }) {
  return (0, import_jsx_runtime13.jsx)(RouterContextProvider, {
    router,
    ...rest,
    children: (0, import_jsx_runtime13.jsx)(Matches, {})
  });
}

// node_modules/@tanstack/react-router/dist/esm/ScrollRestoration.js
function useScrollRestoration() {
  setupScrollRestoration(useRouter(), true);
}
function ScrollRestoration2(_props) {
  useScrollRestoration();
  if (true) console.warn("The ScrollRestoration component is deprecated. Use createRouter's `scrollRestoration` option instead.");
  return null;
}
function useElementScrollRestoration(options) {
  useScrollRestoration();
  return getElementScrollRestorationEntry(useRouter(), options);
}

// node_modules/@tanstack/react-router/dist/esm/useBlocker.js
var React$114 = __toESM(require_react(), 1);
function _resolveBlockerOpts(opts, condition) {
  if (opts === void 0) return {
    shouldBlockFn: () => true,
    withResolver: false
  };
  if ("shouldBlockFn" in opts) return opts;
  if (typeof opts === "function") {
    const shouldBlock2 = Boolean(condition ?? true);
    const _customBlockerFn2 = async () => {
      if (shouldBlock2) return await opts();
      return false;
    };
    return {
      shouldBlockFn: _customBlockerFn2,
      enableBeforeUnload: shouldBlock2,
      withResolver: false
    };
  }
  const shouldBlock = Boolean(opts.condition ?? true);
  const fn = opts.blockerFn;
  const _customBlockerFn = async () => {
    if (shouldBlock && fn !== void 0) return await fn();
    return shouldBlock;
  };
  return {
    shouldBlockFn: _customBlockerFn,
    enableBeforeUnload: shouldBlock,
    withResolver: fn === void 0
  };
}
function useBlocker(opts, condition) {
  const { shouldBlockFn, enableBeforeUnload = true, disabled = false, withResolver = false } = _resolveBlockerOpts(opts, condition);
  const router = useRouter();
  const { history } = router;
  const [resolver, setResolver] = React$114.useState({
    status: "idle",
    current: void 0,
    next: void 0,
    action: void 0,
    proceed: void 0,
    reset: void 0
  });
  React$114.useEffect(() => {
    const blockerFnComposed = async (blockerFnArgs) => {
      function getLocation(location) {
        const parsedLocation = router.parseLocation(location);
        const matchedRoutes = router.getMatchedRoutes(parsedLocation.pathname);
        if (matchedRoutes.foundRoute === void 0) return {
          routeId: "__notFound__",
          fullPath: parsedLocation.pathname,
          pathname: parsedLocation.pathname,
          params: matchedRoutes.routeParams,
          search: router.options.parseSearch(location.search)
        };
        return {
          routeId: matchedRoutes.foundRoute.id,
          fullPath: matchedRoutes.foundRoute.fullPath,
          pathname: parsedLocation.pathname,
          params: matchedRoutes.routeParams,
          search: router.options.parseSearch(location.search)
        };
      }
      const current = getLocation(blockerFnArgs.currentLocation);
      const next = getLocation(blockerFnArgs.nextLocation);
      if (current.routeId === "__notFound__" && next.routeId !== "__notFound__") return false;
      const shouldBlock = await shouldBlockFn({
        action: blockerFnArgs.action,
        current,
        next
      });
      if (!withResolver) return shouldBlock;
      if (!shouldBlock) return false;
      const canNavigateAsync = await new Promise((resolve) => {
        setResolver({
          status: "blocked",
          current,
          next,
          action: blockerFnArgs.action,
          proceed: () => resolve(false),
          reset: () => resolve(true)
        });
      });
      setResolver({
        status: "idle",
        current: void 0,
        next: void 0,
        action: void 0,
        proceed: void 0,
        reset: void 0
      });
      return canNavigateAsync;
    };
    return disabled ? void 0 : history.block({
      blockerFn: blockerFnComposed,
      enableBeforeUnload
    });
  }, [
    shouldBlockFn,
    enableBeforeUnload,
    disabled,
    withResolver,
    history,
    router
  ]);
  return resolver;
}
var _resolvePromptBlockerArgs = (props) => {
  if ("shouldBlockFn" in props) return { ...props };
  const shouldBlock = Boolean(props.condition ?? true);
  const fn = props.blockerFn;
  const _customBlockerFn = async () => {
    if (shouldBlock && fn !== void 0) return await fn();
    return shouldBlock;
  };
  return {
    shouldBlockFn: _customBlockerFn,
    enableBeforeUnload: shouldBlock,
    withResolver: fn === void 0
  };
};
function Block(opts) {
  const { children, ...rest } = opts;
  const resolver = useBlocker(_resolvePromptBlockerArgs(rest));
  return children ? typeof children === "function" ? children(resolver) : children : null;
}

// node_modules/@tanstack/react-router/dist/esm/useRouterState.js
function useRouterState(opts) {
  const contextRouter = useRouter({ warn: (opts == null ? void 0 : opts.router) === void 0 });
  const router = (opts == null ? void 0 : opts.router) || contextRouter;
  if (isServer ?? router.isServer) {
    const state = router.stores.__store.get();
    return (opts == null ? void 0 : opts.select) ? opts.select(state) : state;
  }
  return useStore(router.stores.__store, useStructuralSharing(opts, router));
}

// node_modules/@tanstack/react-router/dist/esm/useLocation.js
function useLocation(opts) {
  const router = useRouter();
  if (isServer ?? router.isServer) {
    const location = router.stores.location.get();
    return (opts == null ? void 0 : opts.select) ? opts.select(location) : location;
  }
  return useStore(router.stores.location, useStructuralSharing(opts, router));
}

// node_modules/@tanstack/react-router/dist/esm/useCanGoBack.js
function useCanGoBack() {
  const router = useRouter();
  if (isServer ?? router.isServer) return router.stores.location.get().state.__TSR_index !== 0;
  return useStore(router.stores.location, (location) => location.state.__TSR_index !== 0);
}

// node_modules/@tanstack/react-router/dist/esm/Asset.js
var React$115 = __toESM(require_react(), 1);
var import_jsx_runtime14 = __toESM(require_jsx_runtime(), 1);
var INLINE_CSS_HYDRATION_ATTR = "data-tsr-inline-css";
var noopScriptHandler = () => {
};
function setScriptAttrs(script, attrs) {
  if (!attrs) return;
  for (const [key, value] of Object.entries(attrs)) if (key !== "suppressHydrationWarning" && value !== void 0 && value !== false) script.setAttribute(key, typeof value === "boolean" ? "" : String(value));
}
function Asset(asset) {
  const { attrs, children, nonce, preventScriptHoist } = asset;
  switch (asset.tag) {
    case "title":
      return (0, import_jsx_runtime14.jsx)("title", {
        ...attrs,
        suppressHydrationWarning: true,
        children
      });
    case "meta":
      return (0, import_jsx_runtime14.jsx)("meta", {
        ...attrs,
        suppressHydrationWarning: true
      });
    case "link":
      return (0, import_jsx_runtime14.jsx)("link", {
        ...attrs,
        precedence: (attrs == null ? void 0 : attrs.precedence) ?? ((attrs == null ? void 0 : attrs.rel) === "stylesheet" ? "default" : void 0),
        nonce,
        suppressHydrationWarning: true
      });
    case "style":
      if (asset.inlineCss && (process.env.TSS_INLINE_CSS_ENABLED === "true" || process.env.TSS_INLINE_CSS_ENABLED === void 0 && isServer)) return (0, import_jsx_runtime14.jsx)(InlineCssStyle, {
        attrs,
        nonce,
        children
      });
      return (0, import_jsx_runtime14.jsx)("style", {
        ...attrs,
        dangerouslySetInnerHTML: { __html: children },
        nonce
      });
    case "script":
      return (0, import_jsx_runtime14.jsx)(Script, {
        attrs,
        preventScriptHoist,
        children
      });
    default:
      return null;
  }
}
function InlineCssStyle({ attrs, children, nonce }) {
  const isInlineCssPlaceholder = children === void 0;
  const [hydratedInlineCss] = React$115.useState(() => {
    var _a;
    if (!isInlineCssPlaceholder || typeof document === "undefined") return;
    return ((_a = document.querySelector(`style[${INLINE_CSS_HYDRATION_ATTR}]`)) == null ? void 0 : _a.textContent) ?? void 0;
  });
  const html = isInlineCssPlaceholder ? hydratedInlineCss ?? "" : children ?? "";
  return (0, import_jsx_runtime14.jsx)("style", {
    ...attrs,
    [INLINE_CSS_HYDRATION_ATTR]: "",
    dangerouslySetInnerHTML: { __html: html },
    nonce,
    suppressHydrationWarning: true
  });
}
function Script({ attrs, children, preventScriptHoist }) {
  const router = useRouter();
  const hydrated = useHydrated();
  const dataScript = typeof (attrs == null ? void 0 : attrs.type) === "string" && attrs.type !== "" && attrs.type !== "text/javascript" && attrs.type !== "module";
  if ((attrs == null ? void 0 : attrs.src) && typeof children === "string" && children.trim().length) console.warn("[TanStack Router] <Script> received both `src` and `children`. The `children` content will be ignored. Remove `children` or remove `src`.");
  React$115.useEffect(() => {
    if (dataScript) return;
    if (attrs == null ? void 0 : attrs.src) {
      const normSrc = (() => {
        try {
          const base = document.baseURI || window.location.href;
          return new URL(attrs.src, base).href;
        } catch {
          return attrs.src;
        }
      })();
      for (const el of document.querySelectorAll("script[src]")) if (el.src === normSrc) return;
      const script = document.createElement("script");
      setScriptAttrs(script, attrs);
      document.head.appendChild(script);
      return () => script.remove();
    }
    if (typeof children === "string") {
      const typeAttr = typeof (attrs == null ? void 0 : attrs.type) === "string" ? attrs.type : "text/javascript";
      const nonceAttr = typeof (attrs == null ? void 0 : attrs.nonce) === "string" ? attrs.nonce : void 0;
      for (const el of document.querySelectorAll("script:not([src])")) {
        if (!(el instanceof HTMLScriptElement)) continue;
        const sType = el.getAttribute("type") ?? "text/javascript";
        const sNonce = el.getAttribute("nonce") ?? void 0;
        if (el.textContent === children && sType === typeAttr && sNonce === nonceAttr) return;
      }
      const script = document.createElement("script");
      script.textContent = children;
      setScriptAttrs(script, attrs);
      document.head.appendChild(script);
      return () => script.remove();
    }
  }, [
    attrs,
    children,
    dataScript
  ]);
  if (isServer ?? router.isServer) {
    if (attrs == null ? void 0 : attrs.src) {
      if (!preventScriptHoist) return (0, import_jsx_runtime14.jsx)("script", {
        ...attrs,
        suppressHydrationWarning: true
      });
      return (0, import_jsx_runtime14.jsx)("script", {
        ...attrs,
        onLoad: noopScriptHandler,
        suppressHydrationWarning: true
      });
    }
    if (typeof children === "string") return (0, import_jsx_runtime14.jsx)("script", {
      ...attrs,
      dangerouslySetInnerHTML: { __html: children },
      suppressHydrationWarning: true
    });
    return null;
  }
  if (dataScript && typeof children === "string") return (0, import_jsx_runtime14.jsx)("script", {
    ...attrs,
    suppressHydrationWarning: true,
    dangerouslySetInnerHTML: { __html: children }
  });
  if (!hydrated) {
    if (attrs == null ? void 0 : attrs.src) return (0, import_jsx_runtime14.jsx)("script", {
      ...attrs,
      suppressHydrationWarning: true
    });
    if (typeof children === "string") return (0, import_jsx_runtime14.jsx)("script", {
      ...attrs,
      dangerouslySetInnerHTML: { __html: children },
      suppressHydrationWarning: true
    });
  }
  return null;
}

// node_modules/@tanstack/react-router/dist/esm/headContentUtils.js
var React$116 = __toESM(require_react(), 1);
function buildTagsFromMatches(router, nonce, matches, assetCrossOrigin) {
  var _a;
  const routeMeta = matches.map((match) => match.meta).filter((meta) => meta !== void 0);
  const resultMeta = [];
  const metaByAttribute = {};
  let title;
  for (let i = routeMeta.length - 1; i >= 0; i--) {
    const metas = routeMeta[i];
    for (let j = metas.length - 1; j >= 0; j--) {
      const m = metas[j];
      if (!m) continue;
      if (m.title) {
        if (!title) title = {
          tag: "title",
          children: m.title
        };
      } else if ("script:ld+json" in m) try {
        const json = JSON.stringify(m["script:ld+json"]);
        resultMeta.push({
          tag: "script",
          attrs: { type: "application/ld+json" },
          children: escapeHtml(json)
        });
      } catch {
      }
      else {
        const attribute = m.name ?? m.property;
        if (attribute) if (metaByAttribute[attribute]) continue;
        else metaByAttribute[attribute] = true;
        resultMeta.push({
          tag: "meta",
          attrs: {
            ...m,
            nonce
          }
        });
      }
    }
  }
  if (title) resultMeta.push(title);
  if (nonce) resultMeta.push({
    tag: "meta",
    attrs: {
      property: "csp-nonce",
      content: nonce
    }
  });
  resultMeta.reverse();
  const constructedLinks = matches.flatMap((match) => match.links ?? []).filter((link2) => link2 !== void 0).map((link2) => ({
    tag: "link",
    attrs: {
      ...link2,
      nonce
    }
  }));
  const manifest = (_a = router.ssr) == null ? void 0 : _a.manifest;
  const manifestCssTags = [];
  if (manifest) {
    matches.forEach((match) => {
      var _a2, _b;
      (_b = (_a2 = manifest.routes[match.routeId]) == null ? void 0 : _a2.css) == null ? void 0 : _b.forEach((link2) => {
        const resolvedLink = resolveManifestCssLink(link2);
        manifestCssTags.push({
          tag: "link",
          attrs: {
            rel: "stylesheet",
            ...resolvedLink,
            crossOrigin: getAssetCrossOrigin(assetCrossOrigin, "stylesheet") ?? resolvedLink.crossOrigin,
            suppressHydrationWarning: true,
            nonce
          }
        });
      });
    });
    if (manifest.inlineStyle) manifestCssTags.push({
      tag: "style",
      attrs: {
        ...manifest.inlineStyle.attrs,
        nonce
      },
      children: manifest.inlineStyle.children,
      inlineCss: true
    });
  }
  const preloadLinks = [];
  if (manifest) matches.forEach((match) => {
    var _a2, _b;
    (_b = (_a2 = manifest.routes[match.routeId]) == null ? void 0 : _a2.preloads) == null ? void 0 : _b.forEach((preload) => {
      preloadLinks.push({
        tag: "link",
        attrs: {
          ...getScriptPreloadAttrs(manifest, preload, assetCrossOrigin),
          nonce
        }
      });
    });
  });
  const styles = matches.flatMap((match) => match.styles ?? []).filter((style) => style !== void 0).map(({ children, ...attrs }) => ({
    tag: "style",
    attrs: {
      ...attrs,
      nonce
    },
    children
  }));
  const headScripts = matches.flatMap((match) => match.headScripts ?? []).filter((script) => script !== void 0).map(({ children, ...script }) => ({
    tag: "script",
    attrs: {
      ...script,
      nonce
    },
    children
  }));
  const tags = [];
  appendUniqueUserTags(tags, resultMeta);
  tags.push(...preloadLinks);
  appendUniqueUserTags(tags, constructedLinks);
  tags.push(...manifestCssTags);
  appendUniqueUserTags(tags, styles);
  appendUniqueUserTags(tags, headScripts);
  return tags;
}
var useTags = (assetCrossOrigin) => {
  var _a;
  const router = useRouter();
  const nonce = (_a = router.options.ssr) == null ? void 0 : _a.nonce;
  if (isServer ?? router.isServer) return buildTagsFromMatches(router, nonce, router.stores.matches.get(), assetCrossOrigin);
  const routeMeta = useStore(router.stores.matches, (matches) => {
    return matches.map((match) => match.meta).filter((meta2) => meta2 !== void 0);
  }, deepEqual);
  const meta = React$116.useMemo(() => {
    const resultMeta = [];
    const metaByAttribute = {};
    let title;
    for (let i = routeMeta.length - 1; i >= 0; i--) {
      const metas = routeMeta[i];
      for (let j = metas.length - 1; j >= 0; j--) {
        const m = metas[j];
        if (!m) continue;
        if (m.title) {
          if (!title) title = {
            tag: "title",
            children: m.title
          };
        } else if ("script:ld+json" in m) try {
          const json = JSON.stringify(m["script:ld+json"]);
          resultMeta.push({
            tag: "script",
            attrs: { type: "application/ld+json" },
            children: escapeHtml(json)
          });
        } catch {
        }
        else {
          const attribute = m.name ?? m.property;
          if (attribute) if (metaByAttribute[attribute]) continue;
          else metaByAttribute[attribute] = true;
          resultMeta.push({
            tag: "meta",
            attrs: {
              ...m,
              nonce
            }
          });
        }
      }
    }
    if (title) resultMeta.push(title);
    if (nonce) resultMeta.push({
      tag: "meta",
      attrs: {
        property: "csp-nonce",
        content: nonce
      }
    });
    resultMeta.reverse();
    return resultMeta;
  }, [routeMeta, nonce]);
  const links = useStore(router.stores.matches, (matches) => {
    return matches.flatMap((match) => match.links ?? []).filter((link2) => link2 !== void 0).map((link2) => ({
      tag: "link",
      attrs: {
        ...link2,
        nonce
      }
    }));
  }, deepEqual);
  const manifestCssTags = useStore(router.stores.matches, (matches) => {
    var _a2;
    const manifest = (_a2 = router.ssr) == null ? void 0 : _a2.manifest;
    const tags2 = [];
    if (!manifest) return tags2;
    matches.forEach((match) => {
      var _a3, _b;
      (_b = (_a3 = manifest.routes[match.routeId]) == null ? void 0 : _a3.css) == null ? void 0 : _b.forEach((link2) => {
        const resolvedLink = resolveManifestCssLink(link2);
        tags2.push({
          tag: "link",
          attrs: {
            rel: "stylesheet",
            ...resolvedLink,
            crossOrigin: getAssetCrossOrigin(assetCrossOrigin, "stylesheet") ?? resolvedLink.crossOrigin,
            suppressHydrationWarning: true,
            nonce
          }
        });
      });
    });
    if (manifest.inlineStyle) tags2.push({
      tag: "style",
      attrs: {
        ...manifest.inlineStyle.attrs,
        nonce
      },
      children: manifest.inlineStyle.children,
      inlineCss: true
    });
    return tags2;
  }, deepEqual);
  const preloadLinks = useStore(router.stores.matches, (matches) => {
    var _a2;
    const preloadLinks2 = [];
    const manifest = (_a2 = router.ssr) == null ? void 0 : _a2.manifest;
    if (!manifest) return preloadLinks2;
    matches.forEach((match) => {
      var _a3, _b;
      (_b = (_a3 = manifest.routes[match.routeId]) == null ? void 0 : _a3.preloads) == null ? void 0 : _b.forEach((preload) => {
        preloadLinks2.push({
          tag: "link",
          attrs: {
            ...getScriptPreloadAttrs(manifest, preload, assetCrossOrigin),
            nonce
          }
        });
      });
    });
    return preloadLinks2;
  }, deepEqual);
  const styles = useStore(router.stores.matches, (matches) => {
    return matches.flatMap((match) => match.styles ?? []).filter((style) => style !== void 0).map(({ children, ...attrs }) => ({
      tag: "style",
      attrs: {
        ...attrs,
        nonce
      },
      children
    }));
  }, deepEqual);
  const headScripts = useStore(router.stores.matches, (matches) => {
    return matches.flatMap((match) => match.headScripts ?? []).filter((script) => script !== void 0).map(({ children, ...script }) => ({
      tag: "script",
      attrs: {
        ...script,
        nonce
      },
      children
    }));
  }, deepEqual);
  const tags = [];
  appendUniqueUserTags(tags, meta);
  tags.push(...preloadLinks);
  appendUniqueUserTags(tags, links);
  tags.push(...manifestCssTags);
  appendUniqueUserTags(tags, styles);
  appendUniqueUserTags(tags, headScripts);
  return tags;
};

// node_modules/@tanstack/react-router/dist/esm/Scripts.js
var import_react8 = __toESM(require_react(), 1);
var import_jsx_runtime15 = __toESM(require_jsx_runtime(), 1);
var Scripts = () => {
  var _a;
  const router = useRouter();
  const nonce = (_a = router.options.ssr) == null ? void 0 : _a.nonce;
  const getAssetScripts = (matches) => {
    var _a2, _b, _c;
    const assetScripts2 = [];
    const manifest = (_a2 = router.ssr) == null ? void 0 : _a2.manifest;
    if (!manifest) return [];
    for (const match of matches) {
      const scripts = (_b = manifest.routes[match.routeId]) == null ? void 0 : _b.scripts;
      if (!scripts) continue;
      for (const asset of scripts) assetScripts2.push({
        tag: "script",
        attrs: {
          ...asset.attrs,
          nonce
        },
        children: asset.children,
        ...typeof ((_c = asset.attrs) == null ? void 0 : _c.src) === "string" ? { preventScriptHoist: true } : {}
      });
    }
    return assetScripts2;
  };
  const getScripts = (matches) => matches.map((match) => match.scripts).flat(1).filter(Boolean).map(({ children, ...script }) => ({
    tag: "script",
    attrs: {
      ...script,
      suppressHydrationWarning: true,
      nonce
    },
    children
  }));
  if (isServer ?? router.isServer) {
    const activeMatches = router.stores.matches.get();
    const assetScripts2 = getAssetScripts(activeMatches);
    return renderScripts(router, getScripts(activeMatches), assetScripts2);
  }
  const assetScripts = useStore(router.stores.matches, getAssetScripts, deepEqual);
  return renderScripts(router, useStore(router.stores.matches, getScripts, deepEqual), assetScripts);
};
function renderScripts(router, scripts, assetScripts) {
  const allScripts = [...scripts, ...assetScripts];
  if ((isServer ?? router.isServer) && router.serverSsr) {
    const serverBufferedScript = router.serverSsr.takeBufferedScripts();
    if (serverBufferedScript) allScripts.unshift(serverBufferedScript);
  }
  return (0, import_jsx_runtime15.jsx)(import_jsx_runtime15.Fragment, { children: allScripts.map((asset, i) => (0, import_react8.createElement)(Asset, {
    ...asset,
    key: `tsr-scripts-${asset.tag}-${i}`
  })) });
}

// node_modules/@tanstack/react-router/dist/esm/HeadContent.js
var import_react9 = __toESM(require_react(), 1);
var import_jsx_runtime16 = __toESM(require_jsx_runtime(), 1);

// node_modules/@tanstack/react-router/dist/esm/HeadContent.dev.js
var React$117 = __toESM(require_react(), 1);
var import_react10 = __toESM(require_react(), 1);
var import_jsx_runtime17 = __toESM(require_jsx_runtime(), 1);
function HeadContent2(props) {
  var _a;
  const tags = useTags(props.assetCrossOrigin);
  const nonce = (_a = useRouter().options.ssr) == null ? void 0 : _a.nonce;
  const hydrated = useHydrated();
  React$117.useEffect(() => {
    if (hydrated) document.querySelectorAll(`link[${DEV_STYLES_ATTR}]`).forEach((el) => el.remove());
  }, [hydrated]);
  return (0, import_jsx_runtime17.jsx)(import_jsx_runtime17.Fragment, { children: (hydrated ? tags.filter((tag) => {
    var _a2;
    return tag.tag !== "link" || ((_a2 = tag.attrs) == null ? void 0 : _a2[DEV_STYLES_ATTR]) !== true;
  }) : tags).map((tag) => (0, import_react10.createElement)(Asset, {
    ...tag,
    key: `tsr-meta-${JSON.stringify(tag)}`,
    nonce
  })) });
}

export {
  reactUse,
  useLayoutEffect2 as useLayoutEffect,
  useAwaited,
  Await,
  CatchBoundary,
  ErrorComponent,
  ClientOnly,
  useHydrated,
  useRouter,
  useMatch,
  useLoaderData,
  useLoaderDeps,
  useParams,
  useSearch,
  useNavigate,
  Navigate,
  useRouteContext,
  useLinkProps,
  createLink,
  Link,
  linkOptions,
  getRouteApi,
  RouteApi,
  Route,
  createRoute,
  createRootRouteWithContext,
  rootRouteWithContext,
  RootRoute,
  createRootRoute,
  createRouteMask,
  NotFoundRoute,
  createFileRoute,
  FileRoute,
  FileRouteLoader,
  LazyRoute,
  createLazyRoute,
  createLazyFileRoute,
  lazyRouteComponent,
  CatchNotFound,
  DefaultGlobalNotFound,
  ScriptOnce,
  Match,
  Outlet,
  Matches,
  useMatchRoute,
  MatchRoute,
  useMatches,
  useParentMatches,
  useChildMatches,
  createRouter,
  Router,
  RouterContextProvider,
  RouterProvider,
  ScrollRestoration2 as ScrollRestoration,
  useElementScrollRestoration,
  useBlocker,
  Block,
  useRouterState,
  useLocation,
  useCanGoBack,
  Asset,
  useTags,
  Scripts,
  HeadContent2 as HeadContent
};
/*! Bundled license information:

use-sync-external-store/cjs/use-sync-external-store-shim.development.js:
  (**
   * @license React
   * use-sync-external-store-shim.development.js
   *
   * Copyright (c) Meta Platforms, Inc. and affiliates.
   *
   * This source code is licensed under the MIT license found in the
   * LICENSE file in the root directory of this source tree.
   *)

use-sync-external-store/cjs/use-sync-external-store-shim/with-selector.development.js:
  (**
   * @license React
   * use-sync-external-store-shim/with-selector.development.js
   *
   * Copyright (c) Meta Platforms, Inc. and affiliates.
   *
   * This source code is licensed under the MIT license found in the
   * LICENSE file in the root directory of this source tree.
   *)
*/
//# sourceMappingURL=chunk-72GR5EZK.js.map
