// Small DOM helpers shared by the components and pages.
// Everything is built with textContent, so data can never inject HTML.

export function createText(tag, className = "", text = "") {
  const element = document.createElement(tag);
  element.className = className;
  element.textContent = text;
  return element;
}

export function createActionButton(label, className, onClick) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = `btn btn-secondary ${className}`;
  button.textContent = label;
  button.addEventListener("click", onClick);
  return button;
}
