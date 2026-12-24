//! VOLTA: where the elements a script gave an `id` are drawn.
//!
//! A script knows the size of an element (`on_size_change`) but not where it
//! sits in the window. A view that annotates the interface, such as the notes
//! veil, needs exactly that: the rectangle of the row or the button under the
//! pointer, whichever view drew it.
//!
//! Nothing here calls into a script. While a window is tracked, every `div`,
//! `h_flex` or `v_flex` with an explicit `id` is wrapped in [`Marked`], which
//! writes its visible rectangle down during prepaint. `window.elements()` reads
//! what was written.
//!
//! GPUI does not prepaint a cached view, so the registry is not rebuilt every
//! frame. Each view replaces its own entries when it is materialized again,
//! and turning tracking on refreshes the window once so that every view is.
//!
//! A cached view keeps the order of the frame it was last drawn in, so that
//! order alone cannot say which of two views is on top: a panel redrawn under
//! a still dialog would win. Each `ShellRoot` is therefore drawn inside a
//! [`layer`], which is never cached and stamps its place every frame; entries
//! sort by the stamp of their layer first. A root that goes away, or a dialog
//! it closes, takes its entries with it ([`forget_layer`], [`forget_view`]).
//!
//! GPUI prepaints a `deferred` element (a dialog, a sheet, a popup, a tooltip)
//! after the whole tree, outside every layer, and paints it over the tree.
//! Such an entry ranks above every entry of the tree. Its layer comes from the
//! view that draws it: a root names its content, dialogs and sheet as members
//! of its layer, and a view nested in an overlay takes its host's.
//!
//! A view that is no longer drawn but still alive leaves its entries behind:
//! the mod of a tab in the background, or a view its host stopped mounting.
//! They are kept, because GPUI may show the view again without building it, and
//! not reported: a root counts while the window's last frame stamped it
//! ([`Frame`]), a nested view while its host's last build mounted it
//! ([`child`]).

use std::{
    cell::{Cell, RefCell},
    collections::{HashMap, HashSet},
};

use gpui::{
    AnyElement, App, Bounds, EntityId, IntoElement, Pixels, Point, SharedString, StyleRefinement,
    Visibility, Window, WindowId, point, size,
};

thread_local! {
    /// Whether any window is tracked: the only cost a window that is not pays.
    static ON: Cell<bool> = const { Cell::new(false) };
    static REGISTRY: RefCell<Registry> = RefCell::new(Registry::default());
    /// The layer being prepainted, so that an element knows whose it is.
    static LAYER: Cell<Option<EntityId>> = const { Cell::new(None) };
    /// While a deferred element is prepainted: its layer and the member view
    /// that brought it, for the views nested inside it.
    static OVER: Cell<Option<(Option<EntityId>, EntityId)>> = const { Cell::new(None) };
}

#[derive(Default)]
struct Registry {
    windows: HashSet<WindowId>,
    views: HashMap<EntityId, ViewEntries>,
    /// Where each layer was prepainted last, in the same count as `order`.
    layers: HashMap<EntityId, (WindowId, u64)>,
    /// The layer of each view a root draws, for what it draws deferred.
    members: HashMap<EntityId, EntityId>,
    /// The last frame of each window.
    frames: HashMap<WindowId, Frame>,
    /// The view each nested view was mounted in last.
    hosts: HashMap<EntityId, EntityId>,
    order: u64,
}

struct ViewEntries {
    window: WindowId,
    entries: Vec<Entry>,
    /// The views mounted in this one when it was built last.
    children: HashSet<EntityId>,
}

/// A frame of a window, as its layers see it.
#[derive(Default)]
struct Frame {
    /// The count before its first layer: a lower stamp is of an earlier frame.
    start: u64,
    /// Until the draw that began it is over. Two draws in one go count as one
    /// frame, which can only report a view for a frame too long.
    open: bool,
}

impl Registry {
    /// Whether the last frame of its window drew this layer.
    fn drawn(&self, owner: EntityId) -> bool {
        self.layers.get(&owner).is_none_or(|(window, stamp)| {
            self.frames.get(window).is_none_or(|frame| *stamp > frame.start)
        })
    }

    /// Whether every host up to the root still mounts `view`.
    fn mounted(&self, mut view: EntityId) -> bool {
        for _ in 0..=self.hosts.len() {
            let Some(host) = self.hosts.get(&view) else { return true };
            if !self.views.get(host).is_some_and(|entries| entries.children.contains(&view)) {
                return false;
            }
            view = *host;
        }
        false
    }
}

struct Entry {
    id: SharedString,
    bounds: Bounds<Pixels>,
    order: u64,
    layer: Option<EntityId>,
    /// Drawn deferred, over the tree: the member view that brought it.
    over: Option<EntityId>,
}

/// One element as `window.elements()` reports it.
#[derive(Debug, Clone, PartialEq)]
pub struct Found {
    pub id: SharedString,
    pub bounds: Bounds<Pixels>,
    /// The view that drew it: two views may use the same `id`.
    pub view: EntityId,
    /// Rank from the bottom: a view drawn over another comes after all of its
    /// elements, and a child comes after its parent.
    pub order: u64,
}

/// Starts or stops tracking `window`. Answers whether anything changed.
///
/// Starting forgets what the window had and refreshes it, so the next frame
/// materializes every view and the registry describes all of them.
pub fn set_tracking(window: &mut Window, cx: &mut App, on: bool) -> bool {
    let id = window.window_handle().window_id();
    let changed = REGISTRY.with(|registry| {
        let mut registry = registry.borrow_mut();
        let changed = if on { registry.windows.insert(id) } else { registry.windows.remove(&id) };
        if changed {
            registry.views.retain(|_, view| view.window != id);
            registry.layers.retain(|_, (window, _)| *window != id);
            registry.frames.remove(&id);
            let Registry { layers, members, views, hosts, .. } = &mut *registry;
            members.retain(|_, owner| layers.contains_key(owner));
            hosts.retain(|_, host| views.contains_key(host));
        }
        ON.with(|flag| flag.set(!registry.windows.is_empty()));
        changed
    });
    if changed && on {
        window.defer(cx, |window, _| window.refresh());
    }
    changed
}

/// Called when a view is materialized: what it drew before is replaced.
pub(crate) fn begin_view(window: &Window) {
    if !ON.with(Cell::get) || super::checking() {
        return;
    }
    let id = window.window_handle().window_id();
    let view = window.current_view();
    REGISTRY.with(|registry| {
        let mut registry = registry.borrow_mut();
        if registry.windows.contains(&id) {
            registry.views.insert(view, ViewEntries {
                window: id,
                entries: Vec::new(),
                children: HashSet::new(),
            });
        }
    });
}

/// Called when the view being built mounts `view` inside itself.
pub(crate) fn child(view: EntityId, window: &Window) {
    if !ON.with(Cell::get) || super::checking() {
        return;
    }
    let host = window.current_view();
    REGISTRY.with(|registry| {
        let mut registry = registry.borrow_mut();
        match registry.views.get_mut(&host) {
            Some(entries) => {
                entries.children.insert(view);
                registry.hosts.insert(view, host);
            }
            // Built by a view that is not recorded: nothing to go by.
            None => {
                registry.hosts.remove(&view);
            }
        }
    });
}

/// Wraps the element a `ShellRoot` draws: `owner` names its layer, and
/// `members` the views whose deferred elements belong to it.
pub fn layer(owner: EntityId, members: Vec<EntityId>, element: AnyElement) -> AnyElement {
    Layer { owner, members, element }.into_any_element()
}

/// Forgets a layer and every entry drawn in it: its root is gone.
pub fn forget_layer(owner: EntityId) {
    if !ON.with(Cell::get) {
        return;
    }
    REGISTRY.with(|registry| {
        let mut registry = registry.borrow_mut();
        registry.layers.remove(&owner);
        registry.members.retain(|_, layer| *layer != owner);
        registry.views.retain(|view, entries| {
            // A view without entries of its own may host one that has some.
            let had = !entries.entries.is_empty();
            entries.entries.retain(|entry| entry.layer != Some(owner));
            *view != owner && !(had && entries.entries.is_empty())
        });
    });
}

/// Forgets what a view drew, and what the views nested in it drew deferred:
/// it is no longer on screen.
pub fn forget_view(view: EntityId) {
    if !ON.with(Cell::get) {
        return;
    }
    REGISTRY.with(|registry| {
        let mut registry = registry.borrow_mut();
        registry.members.remove(&view);
        registry.hosts.remove(&view);
        registry.views.remove(&view);
        for entries in registry.views.values_mut() {
            entries.entries.retain(|entry| entry.over != Some(view));
        }
    });
}

/// The `id` to record an element under, if it is to be recorded at all.
///
/// Not while a source check builds the tree, not for an element the script
/// made `invisible()`, and not for one without an `id` of its own.
pub(crate) fn wants(
    key: &Option<SharedString>, refinement: &StyleRefinement, window: &Window,
) -> Option<SharedString> {
    if !ON.with(Cell::get) || super::checking() {
        return None;
    }
    if refinement.visibility == Some(Visibility::Hidden) {
        return None;
    }
    let key = key.as_ref()?;
    let id = window.window_handle().window_id();
    REGISTRY.with(|registry| registry.borrow().windows.contains(&id)).then(|| key.clone())
}

/// Wraps `element` so that its rectangle is recorded under `id`.
pub(crate) fn mark(element: AnyElement, id: Option<SharedString>) -> AnyElement {
    match id {
        Some(id) => Marked { element, id }.into_any_element(),
        None => element,
    }
}

/// The recorded elements of `window`, optionally only those containing `at`.
pub fn elements(window: &Window, at: Option<Point<Pixels>>) -> Vec<Found> {
    let id = window.window_handle().window_id();
    REGISTRY.with(|registry| {
        let registry = registry.borrow();
        let layer = |entry: &Entry| {
            entry.layer.and_then(|owner| registry.layers.get(&owner)).map_or(0, |(_, stamp)| *stamp)
        };
        let mut found: Vec<((bool, u64, u64), Found)> = registry
            .views
            .iter()
            .filter(|(view, entries)| entries.window == id && registry.mounted(**view))
            .flat_map(|(view, entries)| {
                let drawn = entries
                    .entries
                    .iter()
                    .filter(|entry| entry.layer.is_none_or(|owner| registry.drawn(owner)));
                drawn.map(move |entry| {
                    let found = Found {
                        id: entry.id.clone(),
                        bounds: entry.bounds,
                        view: *view,
                        order: entry.order,
                    };
                    ((entry.over.is_some(), layer(entry), entry.order), found)
                })
            })
            .filter(|(_, found)| at.is_none_or(|at| found.bounds.contains(&at)))
            .collect();
        found.sort_by_key(|(key, _)| *key);
        found
            .into_iter()
            .zip(1..)
            .map(|((_, found), rank)| Found { order: rank, ..found })
            .collect()
    })
}

/// The part of `bounds` that `mask` lets through, if any of it does.
fn clip(bounds: Bounds<Pixels>, mask: Bounds<Pixels>) -> Option<Bounds<Pixels>> {
    let left = bounds.origin.x.max(mask.origin.x);
    let top = bounds.origin.y.max(mask.origin.y);
    let right = (bounds.origin.x + bounds.size.width).min(mask.origin.x + mask.size.width);
    let bottom = (bounds.origin.y + bounds.size.height).min(mask.origin.y + mask.size.height);
    (right > left && bottom > top)
        .then(|| Bounds { origin: point(left, top), size: size(right - left, bottom - top) })
}

// Reuses the element's layout node, like `SizeObserver`: the bounds include borders.
struct Marked {
    element: AnyElement,
    id: SharedString,
}

impl gpui::Element for Marked {
    type RequestLayoutState = ();
    type PrepaintState = ();

    fn id(&self) -> Option<gpui::ElementId> { None }
    fn source_location(&self) -> Option<&'static std::panic::Location<'static>> { None }

    fn request_layout(
        &mut self, _: Option<&gpui::GlobalElementId>, _: Option<&gpui::InspectorElementId>,
        window: &mut Window, cx: &mut App,
    ) -> (gpui::LayoutId, ()) {
        (self.element.request_layout(window, cx), ())
    }

    fn prepaint(
        &mut self, _: Option<&gpui::GlobalElementId>, _: Option<&gpui::InspectorElementId>,
        bounds: Bounds<Pixels>, _: &mut (), window: &mut Window, cx: &mut App,
    ) {
        // Before the children, so that a parent's order is lower than theirs.
        let visible = clip(bounds, window.content_mask().bounds);
        let view = window.current_view();
        let over = REGISTRY.with(|registry| {
            let mut registry = registry.borrow_mut();
            // Outside every layer: GPUI prepaints a deferred element after the
            // tree. Every view of a script is drawn by a `ShellRoot`, in a layer.
            let (layer, over) = match LAYER.with(Cell::get) {
                Some(layer) => (Some(layer), None),
                None => match OVER.with(Cell::get) {
                    Some((layer, host)) => (layer, Some(host)),
                    None => (registry.members.get(&view).copied(), Some(view)),
                },
            };
            if let Some(visible) = visible {
                registry.order += 1;
                let order = registry.order;
                if let Some(entries) = registry.views.get_mut(&view) {
                    entries.entries.push(Entry { id: self.id.clone(), bounds: visible, order, layer, over });
                }
            }
            over.map(|host| (layer, host))
        });
        let outer = over.map(|over| OVER.with(|cell| cell.replace(Some(over))));
        self.element.prepaint(window, cx);
        if let Some(outer) = outer {
            OVER.with(|cell| cell.set(outer));
        }
    }

    fn paint(
        &mut self, _: Option<&gpui::GlobalElementId>, _: Option<&gpui::InspectorElementId>,
        _: Bounds<Pixels>, _: &mut (), _: &mut (), window: &mut Window, cx: &mut App,
    ) {
        self.element.paint(window, cx);
    }
}

// Never cached, so it stamps its place every frame its root is drawn; what is
// prepainted inside it, now or in an earlier frame, belongs to its layer.
struct Layer {
    owner: EntityId,
    members: Vec<EntityId>,
    element: AnyElement,
}

impl gpui::Element for Layer {
    type RequestLayoutState = ();
    type PrepaintState = ();

    fn id(&self) -> Option<gpui::ElementId> { None }
    fn source_location(&self) -> Option<&'static std::panic::Location<'static>> { None }

    fn request_layout(
        &mut self, _: Option<&gpui::GlobalElementId>, _: Option<&gpui::InspectorElementId>,
        window: &mut Window, cx: &mut App,
    ) -> (gpui::LayoutId, ()) {
        (self.element.request_layout(window, cx), ())
    }

    fn prepaint(
        &mut self, _: Option<&gpui::GlobalElementId>, _: Option<&gpui::InspectorElementId>,
        _: Bounds<Pixels>, _: &mut (), window: &mut Window, cx: &mut App,
    ) {
        if ON.with(Cell::get) && !super::checking() {
            let id = window.window_handle().window_id();
            let first = REGISTRY.with(|registry| {
                let mut registry = registry.borrow_mut();
                if !registry.windows.contains(&id) {
                    return false;
                }
                let start = registry.order;
                let frame = registry.frames.entry(id).or_default();
                let first = !frame.open;
                if first {
                    *frame = Frame { start, open: true };
                }
                registry.order += 1;
                let order = registry.order;
                registry.layers.insert(self.owner, (id, order));
                for member in &self.members {
                    registry.members.insert(*member, self.owner);
                    // Drawn by its root, whichever view mounted it before.
                    registry.hosts.remove(member);
                }
                first
            });
            if first {
                cx.defer(move |_| {
                    REGISTRY.with(|registry| {
                        if let Some(frame) = registry.borrow_mut().frames.get_mut(&id) {
                            frame.open = false;
                        }
                    });
                });
            }
        }
        let outer = LAYER.with(|layer| layer.replace(Some(self.owner)));
        self.element.prepaint(window, cx);
        LAYER.with(|layer| layer.set(outer));
    }

    fn paint(
        &mut self, _: Option<&gpui::GlobalElementId>, _: Option<&gpui::InspectorElementId>,
        _: Bounds<Pixels>, _: &mut (), _: &mut (), window: &mut Window, cx: &mut App,
    ) {
        self.element.paint(window, cx);
    }
}

#[cfg(test)]
mod tests {
    use gpui::{Bounds, point, px, size};

    use super::clip;

    fn rect(x: f32, y: f32, w: f32, h: f32) -> Bounds<gpui::Pixels> {
        Bounds { origin: point(px(x), px(y)), size: size(px(w), px(h)) }
    }

    #[test]
    fn clip_keeps_only_what_the_mask_shows() {
        let mask = rect(0., 100., 300., 50.);
        assert_eq!(clip(rect(10., 110., 100., 20.), mask), Some(rect(10., 110., 100., 20.)));
        assert_eq!(
            clip(rect(10., 140., 100., 20.), mask),
            Some(rect(10., 140., 100., 10.)),
            "a row half scrolled out reports the half that shows"
        );
        assert_eq!(clip(rect(10., 150., 100., 20.), mask), None, "a row scrolled out is not there");
        assert_eq!(clip(rect(10., 60., 100., 20.), mask), None);
        assert_eq!(clip(rect(10., 110., 0., 20.), mask), None, "an empty element is not there");
    }
}
