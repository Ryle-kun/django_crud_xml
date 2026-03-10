from django.shortcuts import render

# Create your views here.
from django.views import View
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from .models import Book
import xml.etree.ElementTree as ET


def book_to_xml(book):
    """Helper: convert a Book object to an XML Element"""
    item = ET.Element("book")
    ET.SubElement(item, "id").text = str(book.id)
    ET.SubElement(item, "title").text = book.title
    ET.SubElement(item, "author").text = book.author
    ET.SubElement(item, "published_year").text = str(book.published_year)
    return item


def xml_response(root_element, status=200):
    """Helper: return an HttpResponse with XML content"""
    xml_str = ET.tostring(root_element, encoding="unicode")
    return HttpResponse(xml_str, content_type="application/xml", status=status)


@method_decorator(csrf_exempt, name='dispatch')
class BookListView(View):

    def get(self, request):
        """READ ALL books"""
        books = Book.objects.all()
        root = ET.Element("books")
        for book in books:
            root.append(book_to_xml(book))
        return xml_response(root)

    def post(self, request):
        """CREATE a book"""
        try:
            tree = ET.fromstring(request.body)
            title = tree.findtext("title")
            author = tree.findtext("author")
            published_year = tree.findtext("published_year")

            if not title or not author or not published_year:
                error = ET.Element("error")
                error.text = "Missing required fields: title, author, published_year"
                return xml_response(error, status=400)

            book = Book.objects.create(
                title=title,
                author=author,
                published_year=int(published_year)
            )
            root = ET.Element("response")
            ET.SubElement(root, "message").text = "Book created successfully"
            root.append(book_to_xml(book))
            return xml_response(root, status=201)

        except ET.ParseError:
            error = ET.Element("error")
            error.text = "Invalid XML format"
            return xml_response(error, status=400)


@method_decorator(csrf_exempt, name='dispatch')
class BookDetailView(View):

    def get_book(self, book_id):
        try:
            return Book.objects.get(id=book_id)
        except Book.DoesNotExist:
            return None

    def get(self, request, book_id):
        """READ ONE book"""
        book = self.get_book(book_id)
        if not book:
            error = ET.Element("error")
            error.text = f"Book with id {book_id} not found"
            return xml_response(error, status=404)
        return xml_response(book_to_xml(book))

    def put(self, request, book_id):
        """UPDATE a book"""
        book = self.get_book(book_id)
        if not book:
            error = ET.Element("error")
            error.text = f"Book with id {book_id} not found"
            return xml_response(error, status=404)
        try:
            tree = ET.fromstring(request.body)
            book.title = tree.findtext("title") or book.title
            book.author = tree.findtext("author") or book.author
            year = tree.findtext("published_year")
            if year:
                book.published_year = int(year)
            book.save()
            root = ET.Element("response")
            ET.SubElement(root, "message").text = "Book updated successfully"
            root.append(book_to_xml(book))
            return xml_response(root)
        except ET.ParseError:
            error = ET.Element("error")
            error.text = "Invalid XML format"
            return xml_response(error, status=400)

    def delete(self, request, book_id):
        """DELETE a book"""
        book = self.get_book(book_id)
        if not book:
            error = ET.Element("error")
            error.text = f"Book with id {book_id} not found"
            return xml_response(error, status=404)
        book.delete()
        root = ET.Element("response")
        ET.SubElement(root, "message").text = f"Book with id {book_id} deleted successfully"
        return xml_response(root)
