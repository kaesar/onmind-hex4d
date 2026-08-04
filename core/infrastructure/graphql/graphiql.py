"""Standalone GraphiQL explorer served in dev mode (equivalent of /graphiql)."""
from __future__ import annotations

GRAPHIQL_HTML = """<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>GraphiQL — hex4d</title>
    <link rel="stylesheet" href="https://unpkg.com/graphiql@3/graphiql.min.css" />
  </head>
  <body style="margin: 0; height: 100vh; display: flex;">
    <div id="graphiql" style="height: 100vh; flex: 1;">Loading GraphiQL&hellip;</div>
    <script crossorigin src="https://unpkg.com/react@18/umd/react.production.min.js"></script>
    <script crossorigin src="https://unpkg.com/react-dom@18/umd/react-dom.production.min.js"></script>
    <script src="https://unpkg.com/graphiql@3/graphiql.min.js"></script>
    <script>
      function fetcher(graphQLParams) {
        return fetch("/graphql", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(graphQLParams),
        }).then((response) => response.json());
      }
      const root = ReactDOM.createRoot(document.getElementById("graphiql"));
      root.render(React.createElement(GraphiQL, { fetcher }));
    </script>
  </body>
</html>
"""

__all__ = ["GRAPHIQL_HTML"]
