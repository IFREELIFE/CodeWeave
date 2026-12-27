"""Local screen patterns for the read-only design renderer."""

# Pattern name, section order, primary action, acceptance criterion.
SCREENS = {
    "login": ("Sign in", "Account identifier > Password or passkey > Sign in > Account recovery",
              "Sign in below credentials", "Focus the first invalid field and preserve the account name."),
    "register": ("Create account", "Account details > Credentials > Terms > Create account > Verification",
                 "Create account after required fields", "Show password requirements and a path back to sign in."),
    "reset": ("Reset password", "Account identifier > Recovery request > Verification > New password > Sign in",
              "One action per recovery step", "Handle expired links and allow a new request."),
    "dashboard": ("Metrics dashboard", "Date range & filters > KPI cards > Trend charts > Breakdown > Drill-down",
                  "Filter or inspect a metric", "Label units, time range, stale data and empty series."),
    "list": ("Filterable list", "Sidebar / Top Navigation > Filter & Search Bar > Primary Data Table > Pagination > Detail Panel",
             "Toolbar and row actions", "Retain filters and selection when returning from a detail view."),
    "detail": ("Record details", "Breadcrumb > Record title & status > Grouped fields > Activity history > Related records",
               "Record actions near title", "Keep the return path and distinguish missing data from access errors."),
    "form": ("Create or edit record", "Page title > Grouped fields > Inline validation > Save / Cancel > Confirmation",
             "Save after inputs", "Preserve input on error and warn before discarding unsaved changes."),
    "settings": ("Settings", "Settings groups > Current values > Controls > Save / Reset > Feedback",
                 "Save per group", "Distinguish saved changes, pending edits and disabled controls."),
    "landing": ("Product overview", "Hero > Product benefits > Use cases > Evidence > CTA",
                "Main action in the hero and after evidence", "Keep the primary action and value clear."),
}


def apply_layout(design, page):
    design["page_type"] = page
    if not page:
        return
    # Explicit promotion wins over the upstream density heuristic.
    native = design["source_derivations"]["pattern"]
    if page == "landing" and native != "app_shell" and "Hero" in design["pattern"]["sections"]:
        return
    name, sections, action, goal = SCREENS[page]
    design["pattern"] = {
        "name": name, "sections": sections, "cta_placement": action,
        "color_strategy": "Use semantic colors for text, focus, errors and status.",
        "conversion": goal,
    }
    design["source_identities"]["landing"] = None
    design["source_derivations"]["pattern"] = (
        "app_shell" if page in {"dashboard", "list"} else "local_" + page
    )
