declare module "virtual:books" {
  const books: import("./book").Book[];
  export default books;
}
