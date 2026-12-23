from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install')
class TestAdoptions(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        cls.system = env['school.system'].create({'name': 'Système test'})
        cls.city = env['school.city'].create({'name': 'Ville test'})
        # Années lointaines : la base peut déjà contenir les années en cours,
        # et deux années ne peuvent pas se chevaucher.
        cls.old_year, cls.new_year = env['school.year'].create([
            {'date_start': '2091-09-01', 'date_end': '2092-06-30'},
            {'date_start': '2092-09-01', 'date_end': '2093-06-30'},
        ])
        cls.school_a, cls.school_b = env['school.school'].create([
            {'name': name, 'code': name, 'city_id': cls.city.id,
             'scholar_system_id': cls.system.id}
            for name in ('Test école A', 'Test école B')])
        cls.level_a, cls.level_b = env['school.level'].create([
            {'name': 'CM1', 'school_id': cls.school_a.id},
            {'name': 'CM2', 'school_id': cls.school_b.id}])
        cls.book, cls.other = env['product.product'].create([
            {'name': 'Livre adopté'}, {'name': 'Livre non adopté'}])

    def _adopt(self, level, year, product=None):
        school_list = self.env['school.list'].create({
            'school_id': level.school_id.id,
            'school_level': level.id,
            'school_year': year.id,
            'scholar_system_id': self.system.id,
            'list_line_ids': [(0, 0, {'product_id': (product or self.book).id})],
        })
        # Le tableau est recalculé à chaque ouverture de fiche, pas en cours de
        # transaction : on repart d'un cache vide, comme à l'écran.
        self.env.invalidate_all()
        return school_list

    def test_newest_year_first_then_school(self):
        self._adopt(self.level_b, self.old_year)
        self._adopt(self.level_a, self.old_year)
        self._adopt(self.level_b, self.new_year)
        rows = [(l.school_year, l.school)
                for l in self.book.product_tmpl_id.adoption_line_ids]
        self.assertEqual(rows, [
            (self.new_year, self.school_b),
            (self.old_year, self.school_a),
            (self.old_year, self.school_b),
        ])

    def test_line_shows_city_level_and_state(self):
        school_list = self._adopt(self.level_a, self.new_year)
        line = self.book.product_tmpl_id.adoption_line_ids
        self.assertEqual(line.school_city, self.city)
        self.assertEqual(line.school_level, self.level_a)
        self.assertEqual(line.list_state, 'draft')
        school_list.button_done()
        self.assertEqual(line.list_state, 'done')

    def test_each_book_gets_its_own_lines(self):
        self._adopt(self.level_a, self.new_year)
        templates = (self.book + self.other).product_tmpl_id
        self.assertEqual(len(templates[0].adoption_line_ids), 1)
        self.assertFalse(templates[1].adoption_line_ids)

    def test_school_count_is_unchanged(self):
        self._adopt(self.level_a, self.old_year)
        self._adopt(self.level_a, self.new_year)
        template = self.book.product_tmpl_id
        self.assertEqual(template.adopting_count, 1)
        self.assertEqual(len(template.adoption_line_ids), 2)
