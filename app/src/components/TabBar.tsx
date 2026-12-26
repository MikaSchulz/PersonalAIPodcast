import { NavLink } from "react-router";

import { texts } from "../texts";

const tabs = [
  { to: "/", label: texts.tabs.listen },
  { to: "/serien", label: texts.tabs.series },
  { to: "/gemerkt", label: texts.tabs.marked },
];

export function TabBar() {
  return (
    <nav className="tabbar">
      {tabs.map((tab) => (
        <NavLink key={tab.to} to={tab.to} end={tab.to === "/"}>
          {tab.label}
        </NavLink>
      ))}
    </nav>
  );
}
