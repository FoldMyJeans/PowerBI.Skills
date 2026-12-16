# App audiences and direct access

How viewers reach the reports in a Pro workspace, and how to move them to app only access. Every
viewer needs a Pro licence, because the workspace is not on Premium capacity.

## The ways in

| Path | What it is | Where you see it |
|---|---|---|
| Workspace role | Admin, Member, Contributor, Viewer on the whole workspace | Workspace, Manage access |
| App audience | The people one audience of the workspace app shows its content to | App editor, Audience tab |
| Direct access | A report shared straight to a person ("Share" on the report) | Report, Manage permissions, Direct access |
| Share link | A link that grants access to whoever opens it | Report, Manage permissions, Links |
| Model permission | Read, Build, Reshare on the semantic model behind a report | Model, Manage permissions, or the REST API |

Direct access and share links are the "direct ways". A direct share also writes a model permission,
usually with Build and Reshare (the REST API shows it as `ReadReshareExplore`). Build lets the
person make their own report or Analyze in Excel on the model, outside the app.

## App only setup

1. Keep the workspace for builders only. No Viewer role for readers.
2. Put readers in audiences, one audience per group of reports. A Microsoft 365 or security group
   in the audience beats a list of names: membership changes in the group need no app update.
3. Press Update app. The update grants Read on each model behind the audience's content (the
   model's user list gains plain `Read` entries, one per viewer).
4. Remove the direct ways, in this order, so nobody is cut off in between: add the person to their
   audience, update the app, then remove their direct access.

## Removing direct access

Report, Manage permissions, Direct access, the row's menu, Remove access. The confirm dialog offers
to remove access to the related semantic model too. Leave that box unticked. The app needs Read on
the model, and ticking it removes that Read too.

Removing the report share does not remove Build and Reshare on the model. Cut the model right back
to Read with the REST API (a PUT replaces the right, a POST only adds):

```http
PUT https://api.powerbi.com/v1.0/myorg/groups/{workspaceId}/datasets/{datasetId}/users
{ "identifier": "viewer@abccompany.com", "principalType": "User", "datasetUserAccessRight": "Read" }
```

Then check:

- `GET .../datasets/{datasetId}/users` lists builders with their workspace role rights and viewers
  with plain `Read` only.
- Each report's Direct access tab counts only the workspace members ("3 results found" for three
  admins), and its Links tab says the report has no links.

## The audience editor looks emptier than it is

Every time the app editor opens, each audience's "Specific users or groups" box is empty. The saved
members are still there. They are listed lower in the same panel, under a heading that reads
"Workspace users", with name and email. Do not re-add them before each update. Check that list
instead, and add only new people.

Workspace members never appear in any audience, even right after you add them. A workspace Admin or
Member sees all app content whatever the audiences say, so an audience that lists nobody is still
open to the builders. An audience that holds only a workspace member looks empty and works.

## Things that change for the viewer

- Old workspace links and bookmarks to the report stop working once direct access is gone. Send the
  app link.
- Subscriptions and alerts a person set up on the shared report stop. They set them up again inside
  the app.
- A report or page change reaches app viewers only after Update app.
