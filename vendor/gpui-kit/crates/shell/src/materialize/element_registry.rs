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
}

#[derive(Default)]
struct Registry {
    windows: HashSet<WindowId>,
    views: HashMap<EntityId, ViewEntries>,
    order: u64,
}

struct ViewEntries {
    window: WindowId,
    entries: Vec<Entry>,
}

struct Entry {
    id: SharedString,
    bounds: Bounds<Pixels>,
    order: u64,
}

/// One element as `window.elements()` reports it.
#[derive(Debug, Clone, PartialEq)]
pub(crate) struct Found {
    pub id: SharedString,
    pub bounds: Bounds<Pixels>,
    /// The view that drew it: two views may use the same `id`.
    pub view: EntityId,
    /// Prepaint order within the registry: a child comes after its parent.
    pub order: u64,
}

/// Starts or stops tracking `window`. Answers whether anything changed.
///
/// Starting forgets what the window had and refreshes it, so the next frame
/// materializes every view and the registry describes all of them.
pub(crate) fn set_tracking(window: &mut Window, cx: &mut App, on: bool) -> bool {
    let id = window.window_handle().window_id();
    let changed = REGISTRY.with(|registry| {
        let mut registry = registry.borrow_mut();
        let changed = if on { registry.windows.insert(id) } else { registry.windows.remove(&id) };
        if changed {
            registry.views.retain(|_, view| view.window != id);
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
            registry.views.insert(view, ViewEntries { window: id, entries: Vec::new() });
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
pub(crate) fn elements(window: &Window, at: Option<Point<Pixels>>) -> Vec<Found> {
    let id = window.window_handle().window_id();
    REGISTRY.with(|registry| {
        let registry = registry.borrow();
        let mut found: Vec<Found> = registry
            .views
            .iter()
            .filter(|(_, view)| view.window == id)
            .flat_map(|(view, entries)| {
                entries.entries.iter().map(|entry| Found {
                    id: entry.id.clone(),
                    bounds: entry.bounds,
                    view: *view,
                    order: entry.order,
                })
            })
            .filter(|found| at.is_none_or(|at| found.bounds.contains(&at)))
            .collect();
        found.sort_by_key(|found| found.order);
        found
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

impl IntoElement for Marked {
    type Element = Self;
    fn into_element(self) -> Self { self }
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
        if let Some(visible) = clip(bounds, window.content_mask().bounds) {
            let view = window.current_view();
            REGISTRY.with(|registry| {
                let mut registry = registry.borrow_mut();
                registry.order += 1;
                let order = registry.order;
                if let Some(entries) = registry.views.get_mut(&view) {
                    entries.entries.push(Entry { id: self.id.clone(), bounds: visible, order });
                }
            });
        }
        self.element.prepaint(window, cx);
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
